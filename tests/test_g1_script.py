import importlib.util
from pathlib import Path

from sk_dice.data import build_cohort
from test_data import make_raw

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("g1", ROOT / "scripts/g1_prepare.py")
g1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g1)


def test_g1_helpers_smoke():
    raw = make_raw([{}, {"SMQ020": 1, "SMQ040": 3}, {"SMQ020": 1, "SMQ040": 1, "SMD641": 30, "SMD650": 20},
                    {"SMQ020": 1, "SMQ040": 2, "SMD641": 0}, {"PAQ605": 1, "PAQ610": 2, "PAD615": 30}])
    po, full = build_cohort(raw, use_smoking=False), build_cohort(raw, use_smoking=True)
    sa = g1.smq_audit(raw, set(po.data["SEQN"]))
    assert sa["s2_rows"] == 1 and sa["unexplained_inconsistent"] == 0
    st = g1.cohort_stats(full, True)
    assert st["n"] == 4 and st["smk_status_counts"] == {0: 2, 1: 1, 2: 1}
    rc = g1.rule_check(full.data, True, ROOT / "configs/rule_registry_v1.csv")
    assert rc["valid_rows_formal"] == rc["rows"] and rc["rows_with_registry_violation"] == 0
