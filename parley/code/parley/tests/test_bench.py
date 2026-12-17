"""The simulator benchmark: every built case plays to the end, zero violations, beats the naive buyer."""

import json

from parley.runtime.bench import format_table, run_bench


def test_bench_all_cases_beats_naive_with_zero_violations(tmp_path, monkeypatch):
    import parley.runtime.bench as bench

    monkeypatch.setattr(bench, "BENCH_DIR", tmp_path)
    out = run_bench(seed=0, save=True)
    s = out["summary"]
    assert s["cases"] >= 22
    assert s["guard_violations"] == 0 and s["contradicted"] == 0
    assert s["avg_score"] > s["avg_naive_score"]
    assert s["deals"] >= 20
    assert all(r["rounds"] >= 1 for r in out["rows"])
    for r in out["rows"]:  # no accept above the alternative
        if r["deal"] and r["c_alt"]:
            assert r["c_deal"] < r["c_alt"], r["case"]
    saved = json.loads(next(tmp_path.glob("*.json")).read_text())
    assert saved["summary"] == s
    assert "P01" in format_table(out)
