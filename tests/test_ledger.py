"""BudgetLedger unit tests required by G2 (03 §G2 item 3; 00 §6.1)."""
import numpy as np
import pytest

from sk_dice.ledger import BudgetLedger, GeneratorStalled


class Counter:
    def __init__(self, p_fn):
        self.rows, self.p_fn = 0, p_fn

    def __call__(self, X):
        self.rows += len(X)
        return self.p_fn(X)


def p_first_col(X):
    return X[:, 0]


def test_counts_equal_real_rows():
    m = Counter(p_first_col)
    L = BudgetLedger(m, cap=100)
    for n in (3, 7, 10):
        L.evaluate(np.random.rand(n, 2))
    assert L.used == m.rows == 20 and len(L.log_p) == 20 and not L.exhausted


def test_cap_cuts_batch_first_r_rows_and_no_exception():
    m = Counter(p_first_col)
    L = BudgetLedger(m, cap=5)
    L.evaluate(np.full((3, 2), 0.1))
    X = np.column_stack([np.linspace(0.0, 0.4, 4), np.zeros(4)])
    p = L.evaluate(X)  # r = 2
    assert np.allclose(p[:2], X[:2, 0]) and np.all(p[2:] == 1.0)
    assert L.used == 5 == m.rows and L.exhausted and L.unevaluated == 2
    p2 = L.evaluate(np.zeros((6, 2)))  # after cap: no model call, p = 1.0, no exception
    assert np.all(p2 == 1.0) and m.rows == 5 and L.unevaluated == 8


def test_filtered_rows_not_counted_not_logged():
    m = Counter(p_first_col)
    L = BudgetLedger(m, cap=3, accept_fn=lambda X: X[:, 1] > 0)
    X = np.array([[0.1, 1], [0.2, 0], [0.3, 1], [0.4, 0], [0.05, 1], [0.6, 1]])
    p = L.evaluate(X)
    assert L.rejected == 2 and L.used == 3 == m.rows
    assert p[1] == 1.0 and p[3] == 1.0  # rejected
    assert np.allclose(p[[0, 2, 4]], [0.1, 0.3, 0.05]) and p[5] == 1.0  # 4th accepted row beyond cap
    assert L.unevaluated == 1
    assert not any(np.allclose(r, [0.2, 0]) for r in L.log_X)


def test_verified_outputs_and_unverified():
    L = BudgetLedger(p_first_col, cap=2)
    L.evaluate(np.array([[0.2, 1.0], [0.7, 2.0]]))
    L.evaluate(np.array([[0.1, 3.0]]))  # unevaluated (cap)
    v = L.verified(np.array([[0.2, 1.0], [0.7, 2.0], [0.1, 3.0], [0.2, 1.00000001]]))
    assert v.tolist() == [True, False, False, True]  # p>=0.5 not verified; not-in-log not verified


def test_incumbent_matches_hand_computation():
    L = BudgetLedger(p_first_col, cap=10)
    L.evaluate(np.array([[0.9, 0.0], [0.3, 5.0], [0.4, 2.0], [0.2, 2.0], [0.1, 9.0]]))
    x = np.array([0.0, 0.0])
    dist = lambda X: np.abs(X[:, 1] - x[1])  # noqa: E731
    i, s, d = L.incumbent(dist)
    # p<0.5 rows: (0.3,5), (0.4,2), (0.2,2), (0.1,9); min distance 2 -> tie -> earliest = index 2
    assert i == 2 and d == 2.0 and np.allclose(s, [0.4, 2.0])
    i2, s2, _ = L.incumbent(dist, mask_fn=lambda X: X[:, 1] != 2.0)
    assert i2 == 1 and np.allclose(s2, [0.3, 5.0])
    assert BudgetLedger(p_first_col, 5).incumbent(dist) is None


def test_setup_rows_separate():
    m = Counter(p_first_col)
    L = BudgetLedger(m, cap=2)
    L.setup(np.zeros((50, 2)))
    assert L.setup_rows == 50 and L.used == 0 and len(L.log_p) == 0


def test_stall_guard_only_after_cap():
    L = BudgetLedger(p_first_col, cap=2, stall_rows=10)
    L.evaluate(np.zeros((2, 2)))
    for _ in range(10):
        L.evaluate(np.zeros((1, 2)))
    with pytest.raises(GeneratorStalled):
        L.evaluate(np.zeros((1, 2)))
