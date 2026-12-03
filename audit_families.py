"""Count logical constraints, DIMACS clauses and fresh variables by family.

Run alongside generate.py with its pinned dependencies. Both audited builds must
agree byte for byte with the distributed CNFs. This is bookkeeping, using the
published encoder primitives, rather than a second crossing-number proof.
"""
from collections import defaultdict
from itertools import combinations, permutations
from pathlib import Path
from tempfile import TemporaryDirectory
import lzma

from pysat.card import CardEnc
from pysat.formula import CNF
from generate import BRANCHES, LEFT, MIDDLE, RIGHT, Encoding, clique, complete_minor_paths, edge, graph_edges


def disjoint_cycle_pairs(edges):
    """Count unordered pairs independently of the generator's graph traversal."""
    vertices = sorted({v for e in edges for v in e})
    edges = set(edges)
    cycles = []
    for size in (3, 4):
        for first, *rest in combinations(vertices, size):
            for tail in permutations(rest):
                if tail[0] > tail[-1]:
                    continue
                cycle = (first, *tail)
                if all(edge(v, cycle[(i+1) % size]) in edges for i, v in enumerate(cycle)):
                    cycles.append(set(cycle))
    count = clauses = 0
    for a, b in combinations(cycles, 2):
        if a.isdisjoint(b):
            count += 1
            clauses += len(a) * len(b)
    return count, clauses


def census(name):
    two_ends = name == 'Q14'
    edges = graph_edges(two_ends)
    ends = (LEFT, RIGHT) if two_ends else (LEFT,)
    enc = Encoding(edges)
    rows = defaultdict(lambda: [0, 0, 0])
    rows['switch equations'][2] = len(enc.crossings)

    def account(family, count, operation, *args):
        before = len(enc.clauses), enc.pool.top
        result = operation(*args)
        row = rows[family]
        row[0] += count
        row[1] += len(enc.clauses) - before[0]
        row[2] += enc.pool.top - before[1]
        return result

    rank = account('switch equations', len(enc.crossings), enc.reference_drawing)
    paths = complete_minor_paths(two_ends)
    account('K7 subdivision', 1, enc.at_least_in, {e for path in paths.values() for e in path}, 9)
    if two_ends:
        for end in ends:
            account('end K4 deletion', 1, enc.at_least_in, set(edges) - clique(end[1:]), 12)
    for layer in (*ends, MIDDLE):
        account('clique layers', 1, enc.at_least_in, clique(layer), 1)
    if not two_ends:
        account('middle clique plus cap', 1, enc.at_least_in, clique((*MIDDLE, 10)), 3)
    for end in ends:
        spokes = {edge(i, i % 5 + 5) for i in end}
        account('prisms', 1, enc.at_least_in, clique(end) | clique(MIDDLE) | spokes, 6)

    # Split the two families emitted together by Encoding.subdivisions.
    def odd_branch_pairs(vertices):
        pairs = list(combinations(vertices, 2))
        terms = [enc.cross(e, f) for p, q in combinations(pairs, 2) if set(p).isdisjoint(q)
                 for e in paths[p] for f in paths[q]]
        partial = terms[0]
        for term in terms[1:-1]:
            following = enc.pool.id()
            enc.parity([partial, term, following], 0)
            partial = following
        enc.parity([partial, terms[-1]], 1)

    for five in combinations(BRANCHES, 5):
        account('K5 parity in K7', 1, odd_branch_pairs, five)
    for six in combinations(BRANCHES, 6):
        model = {e for p in combinations(six, 2) for e in paths[p]}
        account('K6 subsets of K7', 1, enc.at_least_in, model, 3)
    if two_ends:
        for end in ends:
            account('end budgets', 3, enc.end_budget, end)
    pair_count, expected_clauses = disjoint_cycle_pairs(edges)
    account('disjoint short cycles', pair_count, enc.short_cycles)
    if rows['disjoint short cycles'][1] != expected_clauses:
        raise ValueError(f'{name}: short-cycle census disagrees with generator')
    clause = [enc.cross((0, 1), (2, 3)), enc.cross((1, 2), (3, 4))]
    account('symmetry', 1, enc.clauses.append, clause)
    for end in ends:
        spokes = {edge(i, i % 5 + 5) for i in end}
        for sink in MIDDLE if two_ends else (*MIDDLE, 10):
            star = {edge(sink, i) for i in MIDDLE if i != sink}
            account('end clique and star', 1, enc.at_least_in, clique(end) | spokes | star, 3)
    limit = 14 if two_ends else 11
    account('total ceiling', 1, enc.cardinality, list(enc.crossings.values()), CardEnc.atmost, limit)

    with TemporaryDirectory() as tmp:
        output = Path(tmp)/'audit.cnf'
        CNF(from_clauses=enc.clauses).to_file(str(output))
        recorded = Path(__file__).with_name(name+'.cnf.xz')
        if output.read_bytes() != lzma.decompress(recorded.read_bytes()):
            raise ValueError(f'{name}: audited formula differs from distributed CNF')
    totals = [sum(row[i] for row in rows.values()) for i in range(3)]
    if totals[1:] != [len(enc.clauses), enc.pool.top]:
        raise ValueError(f'{name}: family totals differ from overall counts')
    print(f'{name}: {len(enc.crossings)} crossing variables, switch rank {rank}; distributed CNF matched')
    return rows, totals


if __name__ == '__main__':
    left, lt = census('E11')
    right, rt = census('Q14')
    print('family,E11 conditions,E11 clauses,E11 variables,Q14 conditions,Q14 clauses,Q14 variables')
    for key in dict.fromkeys([*left, *right]):
        print(','.join(map(str, [key, *left[key], *right[key]])))
    print(','.join(map(str, ['total', *lt, *rt])))
