"""Verify a sphere embedding of the end graph planarized at twelve crossings."""

from itertools import combinations

# Each list is the order of the crossing vertices along the edge, from the smaller endpoint.
CROSSED = {
    (0, 2): [12], (4, 9): [12], (0, 3): [13], (1, 6): [13, 18, 16],
    (1, 2): [14], (3, 4): [14], (5, 7): [16, 15, 17], (6, 8): [15],
    (8, 10): [17, 20, 22], (5, 8): [18], (5, 9): [19], (0, 11): [19],
    (6, 7): [20], (6, 9): [22, 21], (7, 10): [21], (8, 9): [23], (2, 7): [23],
}
ROTATION = {
    0: [1, 13, 5, 19, 12, 4], 1: [0, 4, 14, 3, 13], 2: [14, 4, 12, 23, 3],
    3: [13, 1, 14, 2, 8], 4: [12, 2, 14, 1, 0], 5: [6, 10, 11, 19, 0, 18, 16],
    6: [15, 20, 22, 10, 5, 16], 7: [9, 21, 20, 17, 8, 23], 8: [3, 23, 7, 17, 15, 18],
    9: [12, 19, 10, 21, 7, 23], 10: [11, 5, 6, 22, 21, 9], 11: [19, 5, 10],
    12: [2, 4, 0, 9], 13: [18, 0, 1, 3], 14: [1, 4, 2, 3], 15: [17, 6, 16, 8],
    16: [5, 18, 15, 6], 17: [7, 20, 15, 8], 18: [16, 5, 13, 8], 19: [5, 11, 9, 0],
    20: [22, 6, 17, 7], 21: [22, 7, 9, 10], 22: [10, 6, 20, 21], 23: [8, 2, 9, 7],
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    edges = list(combinations(range(5), 2)) + list(combinations(range(5, 10), 2))
    edges += [(i, i + 5) for i in range(5)] + [(i, 10) for i in range(5, 10)]
    edges += [(0, 11), (5, 11), (10, 11)]
    require(set(CROSSED).issubset(edges), 'unknown edge')
    darts = set()
    crossings = {}
    for u, v in edges:
        path = [u, *CROSSED.get((u, v), []), v]
        for a, b in zip(path, path[1:]):
            require((a, b) not in darts and (b, a) not in darts, 'duplicate segment')
            darts.update(((a, b), (b, a)))
        for a, x, b in zip(path, path[1:], path[2:]):
            crossings.setdefault(x, []).append((u, v))
            around = ROTATION[x]
            require(len(around) == 4 and (around.index(a) - around.index(b)) % 4 == 2,
                    'segments of a single original edge are not opposite')
    require(set(crossings) == set(range(12, 24)), 'wrong crossing labels')
    for incident in crossings.values():
        require(len(incident) == 2 and set(incident[0]).isdisjoint(incident[1]),
                'crossing does not pair two independent edges')
    for u, around in ROTATION.items():
        require(sorted(around) == sorted(v for (a, v) in darts if a == u), 'incorrect rotation')
    unvisited = darts.copy()
    faces = 0
    while unvisited:
        first = next(iter(unvisited))
        dart = first
        while dart in unvisited:
            unvisited.remove(dart)
            u, v = dart
            neighbors = ROTATION[v]
            dart = v, neighbors[(neighbors.index(u) + 1) % len(neighbors)]
        require(dart == first, 'face traversal failed')
        faces += 1
    vertices, edge_count = len(ROTATION), len(darts) // 2
    require(vertices - edge_count + faces == 2, 'positive genus')
    print(f'E planarization: {vertices} vertices, {edge_count} edges, {faces} faces; '
          f'{len(crossings)} alternating crossings.')


if __name__ == '__main__':
    verify()
