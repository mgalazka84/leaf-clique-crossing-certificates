"""Regenerate the two checked DIMACS instances; no SAT solver is invoked."""

import argparse
import hashlib
from itertools import combinations, product
from pathlib import Path

import networkx as nx
from pysat.card import CardEnc, EncType
from pysat.formula import CNF, IDPool


EXPECTED = {
    'E11': 'ff87fd08ac3813a8d942328806b47bdee49a7df8f15f8f7de96bd20ac3b93e1e',
    'Q14': '7a073770e368228a79d70d5bdb3da90f12b7e95fe3479d5452e6ed9e37db1f5a',
}
LEFT = range(5)
MIDDLE = range(5, 10)
RIGHT = range(10, 15)
BRANCHES = (0, *MIDDLE, 10)


def edge(u, v):
    return (u, v) if u < v else (v, u)


def clique(vertices):
    return set(combinations(vertices, 2))


def switches(e, f):
    return [(e, t) for t in f] + [(f, t) for t in e]


def graph_edges(two_ends):
    edges = list(combinations(LEFT, 2)) + list(combinations(MIDDLE, 2))
    if two_ends:
        edges.extend(combinations(RIGHT, 2))
        edges.extend((i, i + 5) for i in (*LEFT, *MIDDLE))
        leaf = 15
    else:
        edges.extend((i, i + 5) for i in LEFT)
        edges.extend((i, 10) for i in MIDDLE)
        leaf = 11
    edges.extend([(0, leaf), (5, leaf), (10, leaf)])
    return edges


def complete_minor_paths(two_ends):
    """The actual internally disjoint branch paths of a K7 subdivision."""
    if two_ends:
        paths = {e: [e] for e in combinations(MIDDLE, 2)}
        for center in (0, 10):
            for b in MIDDLE:
                x = center + b - 5
                paths[edge(center, b)] = [edge(x, b)]
                if x != center:
                    paths[edge(center, b)].insert(0, edge(center, x))
        paths[0, 10] = [(0, 15), (10, 15)]
    else:
        paths = {e: [e] for e in combinations((*MIDDLE, 10), 2)}
        paths[0, 5] = [(0, 5)]
        for b in range(6, 10):
            paths[0, b] = [(0, b - 5), (b - 5, b)]
        paths[0, 10] = [(0, 11), (10, 11)]
    return paths


class Encoding:
    def __init__(self, edges):
        self.edges = edges
        self.pool = IDPool()
        self.clauses = []
        self.crossings = {
            (e, f): self.pool.id(('cross', (e, f)))
            for e, f in combinations(edges, 2) if set(e).isdisjoint(f)
        }

    def cross(self, e, f):
        key = (e, f) if (e, f) in self.crossings else (f, e)
        return self.crossings[key]

    def cardinality(self, literals, relation, bound):
        formula = relation(lits=literals, bound=bound, vpool=self.pool,
                           encoding=EncType.cardnetwrk)
        self.clauses.extend(formula.clauses)

    def at_least_in(self, edges, bound):
        variables = [i for (e, f), i in self.crossings.items() if e in edges and f in edges]
        self.cardinality(variables, CardEnc.atleast, bound)

    def parity(self, variables, target):
        # Forbid exactly the local truth assignments of the wrong parity.
        for bits in product(range(2), repeat=len(variables)):
            if sum(bits) % 2 != target:
                self.clauses.append([-var if bit else var for var, bit in zip(variables, bits)])

    def reference_drawing(self):
        # A vertex-edge switch toggles one coordinate for each relevant incident edge.
        columns = {}
        for (e, f), var in self.crossings.items():
            for key in switches(e, f):
                columns[key] = columns.get(key, 0) | (1 << (var - 1))
        pivots = {}
        independent = {}
        for key, column in columns.items():
            residual = column
            while residual and residual.bit_length() in pivots:
                residual ^= pivots[residual.bit_length()]
            if residual:
                pivots[residual.bit_length()] = residual
                independent[key] = self.pool.id(('switch', key))
        for (e, f), var in self.crossings.items():
            alternate = (e[0] < f[0] < e[1]) != (e[0] < f[1] < e[1])
            relevant = [independent[k] for k in switches(e, f) if k in independent]
            self.parity([var, *relevant], int(alternate))
        return len(pivots)

    def subdivisions(self, paths):
        for size in (5, 6):
            for vertices in combinations(BRANCHES, size):
                restricted = {p: paths[p] for p in combinations(vertices, 2)}
                if size == 6:
                    self.at_least_in({e for segment in restricted.values() for e in segment}, 3)
                    continue
                terms = []
                for x, y in combinations(restricted, 2):
                    if set(x).isdisjoint(y):
                        terms.extend(self.cross(e, f) for e in restricted[x] for f in restricted[y])
                # Independent branch paths of a drawn K5 have odd crossing parity.
                acc = terms[0]
                for term in terms[1:-1]:
                    nxt = self.pool.id()
                    self.parity([acc, term, nxt], 0)
                    acc = nxt
                self.parity([acc, terms[-1]], 1)

    def short_cycles(self):
        graph = nx.Graph(self.edges)
        cycles = {}

        def visit(path):
            if len(path) >= 3 and path[-1] in graph[path[0]] and path[1] < path[-1]:
                cycles[tuple(path)] = {edge(u, v) for u, v in zip(path, path[1:] + path[:1])}
            if len(path) < 4:
                for vertex in graph[path[-1]]:
                    if vertex > path[0] and vertex not in path:
                        visit([*path, vertex])

        for vertex in graph:
            visit([vertex])
        for c1, c2 in combinations(cycles, 2):
            if set(c1).isdisjoint(c2):
                terms = [self.cross(e, f) for e in cycles[c1] for f in cycles[c2]]
                # The full number is even. These clauses alone forbid the singleton case.
                for term in terms:
                    self.clauses.append([-term] + [other for other in terms if other != term])

    def end_budget(self, outer):
        inner_edges = clique(outer)
        nonstar = clique(outer[1:])
        incident, external, internal = [], [], []
        for (e, f), var in self.crossings.items():
            if e in nonstar or f in nonstar:
                incident.append(var)
                if e not in inner_edges or f not in inner_edges:
                    external.append(var)
            if e in inner_edges and f in inner_edges:
                internal.append(var)
        self.cardinality(incident, CardEnc.atmost, 2)
        self.cardinality(external, CardEnc.atmost, 1)
        self.cardinality(internal, CardEnc.atmost, 1)


def generate(name, output_directory):
    two_ends = name == 'Q14'
    edges = graph_edges(two_ends)
    all_edges = set(edges)
    ends = (LEFT, RIGHT) if two_ends else (LEFT,)
    paths = complete_minor_paths(two_ends)
    encoding = Encoding(edges)
    rank = encoding.reference_drawing()
    encoding.at_least_in({e for path in paths.values() for e in path}, 9)
    if two_ends:
        # Each deletion leaves a subdivision of the already verified end graph E.
        for end in ends:
            encoding.at_least_in(all_edges - clique(end[1:]), 12)
    for layer in (*ends, MIDDLE):
        encoding.at_least_in(clique(layer), 1)
    if not two_ends:
        encoding.at_least_in(clique((*MIDDLE, 10)), 3)
    for end in ends:
        matching = {edge(i, i % 5 + 5) for i in end}
        encoding.at_least_in(clique(end) | clique(MIDDLE) | matching, 6)
    encoding.subdivisions(paths)
    if two_ends:
        for end in ends:
            encoding.end_budget(end)
    encoding.short_cycles()
    # The first K5 crosses itself. Permuting the four non-root columns moves an
    # actual crossing to one of the following representatives.
    encoding.clauses.append([encoding.cross((0, 1), (2, 3)), encoding.cross((1, 2), (3, 4))])
    sinks = MIDDLE if two_ends else (*MIDDLE, 10)
    for end in ends:
        matching = {edge(i, i % 5 + 5) for i in end}
        for sink in sinks:
            star = {edge(sink, i) for i in MIDDLE if i != sink}
            encoding.at_least_in(clique(end) | matching | star, 3)
    limit = 14 if two_ends else 11
    encoding.cardinality(list(encoding.crossings.values()), CardEnc.atmost, limit)
    output = output_directory / f'{name}.cnf'
    CNF(from_clauses=encoding.clauses).to_file(str(output))
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    if digest != EXPECTED[name]:
        raise RuntimeError(f'{output} has unexpected hash {digest}. Use the pinned dependency versions.')
    print(f'{name}: {len(edges)} edges, {len(encoding.crossings)} crossing pairs, rank {rank}, '
          f'{encoding.pool.top} variables, {len(encoding.clauses)} clauses, SHA256 {digest}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', nargs='?', choices=(*EXPECTED, 'both'), default='both')
    parser.add_argument('--out', type=Path, default=Path('.'))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name in EXPECTED if args.case == 'both' else (args.case,):
        generate(name, args.out)
