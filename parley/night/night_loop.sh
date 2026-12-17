#!/usr/bin/env bash
# Overnight build loop for Parley.
# Calls Claude Code headless again and again with a fresh context. Memory between iterations
# lives in night/NIGHT_STATE.md. Stops on STATUS: DONE, the budget, the deadline, a STOP file,
# or repeated failures.
#
# Usage (from the repo root, the folder with Home.md):
#   export ANTHROPIC_API_KEY=sk-ant-...      # or have Claude Code already logged in
#   bash night/night_loop.sh
# Optional overrides:
#   BUDGET_USD=80 DEADLINE=09:00 MODEL=sonnet MODEL_FIRST=opus MAX_TURNS=80 bash night/night_loop.sh
# To stop gracefully at any time:  touch night/STOP

set -u

BUDGET_USD="${BUDGET_USD:-80}"         # hard stop for Claude Code spend (leaves ~$20 headroom of $100)
DEADLINE="${DEADLINE:-09:00}"          # local time to stop starting new iterations
MODEL="${MODEL:-sonnet}"               # workhorse model for iterations 2..n
MODEL_FIRST="${MODEL_FIRST:-opus}"     # iteration 1 (reading + planning) on the strongest model
MAX_TURNS="${MAX_TURNS:-80}"           # tool turns per iteration (bounds cost and context)
MAX_ITERS="${MAX_ITERS:-40}"
MAX_FAILS="${MAX_FAILS:-6}"

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1
[ -f Home.md ] || { echo "Run me from the vault root (the folder with Home.md)."; exit 1; }
command -v claude >/dev/null || { echo "Claude Code CLI not found: npm i -g @anthropic-ai/claude-code"; exit 1; }
PY="$(command -v python3.12 || command -v python3)"

mkdir -p night/logs night/screens
LOG="night/logs/loop.log"
say() { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$LOG"; }

# Keep the Mac awake while this script runs (lid must stay open, power plugged in).
if command -v caffeinate >/dev/null; then caffeinate -dimsu -w $$ & fi

# Deadline as epoch (macOS BSD date, with a GNU fallback); if it has already passed today, use tomorrow.
today="$(date +%Y-%m-%d)"
DL_EPOCH="$(date -j -f '%Y-%m-%d %H:%M' "$today $DEADLINE" +%s 2>/dev/null || date -d "$today $DEADLINE" +%s)"
[ "$DL_EPOCH" -le "$(date +%s)" ] && DL_EPOCH=$((DL_EPOCH + 86400))

# Work on our own branch; never touch main's history.
if [ -n "$(git status --porcelain)" ]; then
  git add -A && git commit -qm "night: snapshot before overnight loop" && say "committed pre-loop snapshot"
fi
if git rev-parse --verify -q night/mvp >/dev/null; then git checkout -q night/mvp; else git checkout -qb night/mvp; fi
say "branch $(git branch --show-current), budget \$$BUDGET_USD, deadline $DEADLINE, models $MODEL_FIRST/$MODEL"

spent="0"; fails=0; iter=0
add() { "$PY" -c "print(round(float('$1')+float('$2'),4))"; }
ge()  { "$PY" -c "import sys; sys.exit(0 if float('$1')>=float('$2') else 1)"; }

while :; do
  iter=$((iter + 1))
  [ -f night/STOP ] && { say "STOP file found - stopping"; break; }
  [ "$iter" -gt "$MAX_ITERS" ] && { say "max iterations reached"; break; }
  head -1 night/NIGHT_STATE.md 2>/dev/null | grep -q "STATUS: DONE" && { say "STATUS: DONE - finished"; break; }
  ge "$spent" "$BUDGET_USD" && { say "budget reached (\$$spent) - stopping"; break; }
  now="$(date +%s)"; [ "$now" -ge "$DL_EPOCH" ] && { say "deadline reached - stopping"; break; }
  mins_left=$(( (DL_EPOCH - now) / 60 ))

  m="$MODEL"; [ "$iter" -eq 1 ] && [ ! -f night/NIGHT_STATE.md ] && m="$MODEL_FIRST"
  PROMPT="Overnight loop, iteration $iter. Local time $(date '+%H:%M'); about $mins_left minutes remain until the $DEADLINE deadline. Claude Code spend so far about \$$spent of \$$BUDGET_USD.
Read night/NIGHT_BUILD_PROMPT.md completely and follow it exactly, starting with its section 1 (loop protocol). Your memory from previous iterations is night/NIGHT_STATE.md.
Time rule: if fewer than 75 minutes remain, stop feature work and do M9 (seed, RUN_ME.md, docs), the final acceptance checks of section 7 and night/MORNING_REPORT.md, so the repo is demo-ready at the deadline.
End this iteration with everything committed and NIGHT_STATE.md updated, then reply with one line: ITERATION DONE: <summary>."

  say "iteration $iter start (model $m, ~$mins_left min left)"
  out="night/logs/iter-$(printf %02d "$iter").json"
  claude -p "$PROMPT" --model "$m" --max-turns "$MAX_TURNS" --output-format json \
         --dangerously-skip-permissions > "$out" 2> "night/logs/iter-$(printf %02d "$iter").err"
  rc=$?

  cost="$("$PY" - "$out" <<'EOF'
import json, sys
try:
    d = json.load(open(sys.argv[1]))
    if isinstance(d, list):  # some versions emit a list of messages; the last is the result
        d = d[-1]
    print(d.get("total_cost_usd") or d.get("cost_usd") or 0)
except Exception:
    print(0)
EOF
)"
  summary="$("$PY" - "$out" <<'EOF'
import json, sys
try:
    d = json.load(open(sys.argv[1]))
    d = d[-1] if isinstance(d, list) else d
    print((d.get("subtype", "") + " | " + str(d.get("result", ""))[-200:]).replace("\n", " "))
except Exception as e:
    print(f"no json result ({e})")
EOF
)"
  spent="$(add "$spent" "$cost")"
  say "iteration $iter end rc=$rc cost=\$$cost total=\$$spent :: $summary"

  # Safety net: commit anything the iteration left uncommitted (.env is gitignored).
  if [ -n "$(git status --porcelain)" ]; then
    git add -A
    if git diff --cached | grep -qiE "sk-ant-[a-z0-9_-]{10,}"; then
      git reset -q   # unstage only; nothing is lost
      say "WARNING: possible API key in the changes - NOT committing; stopping"; break
    fi
    git commit -qm "night: wip after iteration $iter" && say "safety-net commit"
  fi

  # A max-turns stop is normal (non-zero rc but a cost). Only "no result at all" is a failure.
  if ! ge "$cost" "0.0001"; then
    fails=$((fails + 1)); say "failure $fails/$MAX_FAILS (rate limit or error?) - backing off"
    [ "$fails" -ge "$MAX_FAILS" ] && { say "too many failures - stopping"; break; }
    sleep $((60 * fails))
  else
    fails=0
  fi
done

say "loop finished after $((iter - 1)) iterations, about \$$spent spent. Read night/MORNING_REPORT.md and night/logs/loop.log"
