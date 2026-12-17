import { useState } from "react";
import type { BenchRow } from "../types";
import { eur } from "../lib/format";

const H = 180;
const BAR = 22;
const GAP = 10;
const LEFT = 36;

/** Score per case (one series, one hue). Dashed line = average. A bar shows its case on hover and focus. */
export function ScoreChart({ rows, avg }: { rows: BenchRow[]; avg: number }) {
  const [hot, setHot] = useState<number | null>(null);
  const w = LEFT + rows.length * (BAR + GAP);
  const y = (v: number) => H - v * H;
  const r = hot === null ? null : rows[hot];
  return (
    <div
      className="relative max-w-4xl overflow-x-auto rounded-xl border border-line bg-white p-4 shadow-card"
      data-testid="score-chart"
    >
      <div className="mb-2 flex items-baseline justify-between">
        <h2 className="text-sm font-semibold text-slate-900">Score per case</h2>
        <span className="text-xs text-slate-500">
          dashed line: average {avg.toFixed(2)}
        </span>
      </div>
      <svg
        width={w}
        height={H + 38}
        role="img"
        aria-label="Score per benchmark case"
      >
        <g transform="translate(0 8)">
          {[0, 0.5, 1].map((t) => (
            <g key={t}>
              <line
                x1={LEFT - 6}
                x2={w}
                y1={y(t)}
                y2={y(t)}
                stroke="#e2e8f0"
                strokeWidth={1}
              />
              <text
                x={LEFT - 10}
                y={y(t) + 4}
                textAnchor="end"
                fontSize={10}
                fill="#64748b"
              >
                {t.toFixed(1)}
              </text>
            </g>
          ))}
          {rows.map((row, i) => {
            const s = row.score ?? 0;
            const x = LEFT + i * (BAR + GAP);
            return (
              <g
                key={row.case}
                onMouseEnter={() => setHot(i)}
                onMouseLeave={() => setHot(null)}
                onFocus={() => setHot(i)}
                onBlur={() => setHot(null)}
                tabIndex={0}
              >
                <rect
                  x={x - GAP / 2}
                  y={0}
                  width={BAR + GAP}
                  height={H + 30}
                  fill="transparent"
                />
                <path
                  d={`M${x},${H} V${y(s) + 4} Q${x},${y(s)} ${x + 4},${y(s)} H${x + BAR - 4} Q${x + BAR},${y(s)} ${x + BAR},${y(s) + 4} V${H} Z`}
                  fill={row.deal ? "#059669" : "#cbd5e1"}
                  opacity={hot === null || hot === i ? 1 : 0.55}
                />
                <text
                  x={x + BAR / 2}
                  y={H + 14}
                  textAnchor="middle"
                  fontSize={9}
                  fill="#64748b"
                >
                  {row.case.replace("case:", "")}
                </text>
              </g>
            );
          })}
          <line
            x1={LEFT - 6}
            x2={w}
            y1={y(avg)}
            y2={y(avg)}
            stroke="#0f172a"
            strokeWidth={1.5}
            strokeDasharray="4 3"
          />
        </g>
      </svg>
      {r && hot !== null && (
        <div
          className="pointer-events-none absolute top-10 z-10 rounded-lg bg-slate-900 px-3 py-2 text-xs text-white shadow-lg"
          style={{
            left: Math.min(Math.max(LEFT + hot * (BAR + GAP) - 40, 8), 560),
          }}
        >
          <div className="font-semibold">
            {r.case.replace("case:", "")} · {r.type.replace(/_/g, " ")}
          </div>
          <div className="tabular-nums">
            score {r.score?.toFixed(2) ?? "–"} · {r.rounds} rounds
          </div>
          <div className="tabular-nums">C deal {eur(r.c_deal)}</div>
        </div>
      )}
    </div>
  );
}
