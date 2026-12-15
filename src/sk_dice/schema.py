"""Feature schema (protocol v1.0 §3.1, configs/protocol_v1.yaml)."""
from __future__ import annotations

NA = 0  # canonical sentinel for structural N/A (all children)

PAQ_GROUPS = {
    "VIG_WORK": ("PAQ605", "PAQ610", "PAD615"),
    "MOD_WORK": ("PAQ620", "PAQ625", "PAD630"),
    "TRANSPORT": ("PAQ635", "PAQ640", "PAD645"),
    "VIG_REC": ("PAQ650", "PAQ655", "PAD660"),
    "MOD_REC": ("PAQ665", "PAQ670", "PAD675"),
}
PAQ_PARENTS = [g[0] for g in PAQ_GROUPS.values()]
PAQ_DAYS = [g[1] for g in PAQ_GROUPS.values()]
PAQ_MINS = [g[2] for g in PAQ_GROUPS.values()]
PAQ_VARS = [v for g in PAQ_GROUPS.values() for v in g]

SMOKING = ("SMQ020", "SMK_STATUS", "SMD650")

BASE = ["RIDAGEYR", "RIAGENDR", "BMXBMI", "PAD680"]


def canonical_features(use_smoking: bool) -> list[str]:
    return BASE + PAQ_VARS + (list(SMOKING) if use_smoking else [])


def children(use_smoking: bool) -> list[str]:
    return PAQ_DAYS + PAQ_MINS + (["SMK_STATUS", "SMD650"] if use_smoking else [])


CATEGORICAL_CHILDREN = {"SMK_STATUS": {1: "SMK_FORMER", 2: "SMK_CURRENT"}}
