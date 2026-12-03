"""Test the crossing-parity and crossing-budget encoders on K5 and K6.

Run beside generate.py with its pinned requirements: python check_small_graphs.py.
"""

from itertools import combinations

from pysat.card import CardEnc
from pysat.solvers import Solver

from generate import Encoding


# The first five points give a one-crossing drawing. All six give three crossings.
POINTS = ((1, 2), (1, 4), (4, 4), (0, 1), (0, 6), (6, 5))


def orientation(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def crossing_pairs(points, edges):
    """Use exact segment intersections, independently of the SAT encoding."""
    if any(orientation(*triple) == 0 for triple in combinations(points, 3)):
        raise ValueError("The chosen drawing has three collinear vertices")
    result = set()
    for e, f in combinations(edges, 2):
        a, b = (points[i] for i in e)
        c, d = (points[i] for i in f)
        if (orientation(a, b, c) * orientation(a, b, d) < 0 and
                orientation(c, d, a) * orientation(c, d, b) < 0):
            result.add((e, f))
    return result


def check(order, optimum):
    points = POINTS[:order]
    edges = list(combinations(range(order), 2))
    crosses = crossing_pairs(points, edges)
    if len(crosses) != optimum:
        raise ValueError(f"Unexpected number of straight-line crossings in K{order}")
    for budget in (optimum - 1, optimum):
        encoding = Encoding(edges)
        encoding.reference_drawing()
        encoding.short_cycles()
        encoding.cardinality(list(encoding.crossings.values()), CardEnc.atmost, budget)
        with Solver(name="g4", bootstrap_with=encoding.clauses) as solver:
            sat = solver.solve()
            if sat != (budget == optimum):
                raise ValueError(f"Unexpected SAT result for K{order} at budget {budget}")
            if sat:
                # Fix every crossing variable to the independently computed geometric vector.
                mask = [var if pair in crosses else -var
                        for pair, var in encoding.crossings.items()]
                if not solver.solve(assumptions=mask):
                    raise ValueError(f"The encoding rejects the drawing of K{order}")
        result = "SAT (fixed geometric vector also SAT)" if sat else "UNSAT"
        print(f"K{order} at most {budget}: {result}")


if __name__ == "__main__":
    check(5, 1)
    check(6, 3)
