"""The application service: the one permission path for everything that reads or changes state.

The API routes and the Copilot's commands both call these methods, so a rule enforced here (read-only mode, the
autonomy policy, one decision per approval) holds for the UI, the API and the chat alike.
"""

import json

from ..config import RUNS_DIR
from ..core.domain import Policy
from ..knowledge.cases import get_case
from ..knowledge.dossier import build_world_dossier
from ..knowledge.intake import case_from_email
from .bench import latest_bench
from .events import read_events


class ReadOnlyError(PermissionError):
    pass


class AppService:
    def __init__(self, store, runner, world, read_only=False):
        self.store, self.runner, self.world = store, runner, world
        self.read_only = read_only

    def _write(self):
        if self.read_only:
            raise ReadOnlyError("the server is in read-only mode")

    # -- reads ------------------------------------------------------------------------------------

    def cases(self):
        out = []
        for row in self.store.list_cases():
            row["policy"] = self.store.get_policy(row["case_id"]).model_dump()
            row["pending_approvals"] = len(self.store.approvals("pending", row["case_id"]))
            out.append(row)
        return out

    def case(self, case_id):
        row = self.store.get_case(case_id)
        if row is None:
            raise KeyError(case_id)
        row["policy"] = self.store.get_policy(case_id).model_dump()
        row["threads"] = self.store.threads(case_id)
        row["approvals"] = self.store.approvals(case_id=case_id)
        return row

    def dossier(self, case_id, supplier_id=None):
        case = self.store.get_case(case_id)["case_file"]
        sid = supplier_id or case["suppliers"][0]
        d = build_world_dossier(self.world, case, sid, case["buyer"]["current_unit_price"], self.world.facts)
        return d.to_dict()

    def thread(self, case_id, thread_id):
        return self.store.messages(case_id, thread_id)

    def events(self, case_id, after_id=0):
        return self.store.events(case_id, after_id)

    def bench(self):
        return latest_bench()

    def runs(self):
        rows = []
        for d in sorted(RUNS_DIR.glob("*")) if RUNS_DIR.exists() else []:
            files = sorted(d.glob("*.jsonl"))
            if files:
                rows.append({"run_id": d.name, "files": [f.name for f in files]})
        return rows

    def run(self, run_id):
        d = self.runner.run_root / run_id
        if not d.is_dir():
            raise KeyError(run_id)
        return {f.stem: read_events(f) for f in sorted(d.glob("*.jsonl"))}

    # -- writes (every one checks the server mode first) ------------------------------------------

    def start_case(self, ref=None, *, email=None, level=None, env_kind="sim", seed=0):
        """Open a case from a built case id (P01), a pasted supplier e-mail, or a case dict, and start it."""
        self._write()
        if email:
            case = case_from_email(email, self.world)
        elif isinstance(ref, dict):
            case = ref
        else:
            case = get_case(ref, self.world)
        existing = self.store.get_case(case["case_id"])
        if existing and existing["status"] in ("done", "killed", "error"):
            self.store.reset_case(case["case_id"])
        self.runner.create(case, level=level, env_kind=env_kind, env_config={"seed": seed})
        self.runner.start(case["case_id"])
        return case["case_id"]

    def approve(self, approval_id, note="", by="buyer"):
        self._write()
        return self.runner.decide(approval_id, True, note, by)

    def reject(self, approval_id, note="", by="buyer"):
        self._write()
        return self.runner.decide(approval_id, False, note, by)

    def pause(self, case_id):
        self._write()
        self.runner.pause(case_id)

    def resume(self, case_id):
        self._write()
        self.runner.resume(case_id)

    def kill(self, case_id):
        self._write()
        self.runner.kill(case_id)

    def set_level(self, level, case_id="*"):
        self._write()
        self.store.set_policy(Policy(level=level), case_id)

    def instruct(self, case_id, thread_id, text):
        """A note to our agent for one thread (never sent to the supplier)."""
        self._write()
        if self.store.get_policy(case_id).level == "L0":
            raise PermissionError("L0 is suggest only: notes are not used")
        self.runner.add_note(case_id, thread_id, text[:1000])

    def dump(self, obj):
        return json.loads(json.dumps(obj, default=str))
