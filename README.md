# The Last Six-Vertex Case for Crossing Numbers of Cartesian Products with Paths

Computational supplement to the paper by Marek Gałązka and Hanna Wdowicka. The two certificate instances are named `E11` (the terminal block) and `Q14` (the three-layer product). Their input formulas and proof traces are included alongside the generator so that each lower bound can be independently checked.

## Certified results

This package proves two lower bounds for the graph H obtained by adding a leaf at vertex 0 of K₅. Write Pₙ for the path with n edges. The end graph E is H □ P₁ together with a vertex adjacent to the six vertices in its second layer. The three-layer graph Q is H □ P₂. The certificates prove cr(E) ≥ 12 and cr(Q) ≥ 15, in that order. A rotation system included here realizes cr(E) = 12. The uniform upper-bound construction and the argument for longer paths are in the accompanying manuscript.

## Replay

Run these commands from this directory on a POSIX system with Python 3.11 or later and a C compiler. Verification takes roughly a minute on the test machine. No third-party Python packages are needed for replay. `verify.py` builds the included `drat-trim.c` with optimization, decompresses the DIMACS and binary DRAT files, checks their SHA-256 values and runs the verifier. Both runs must report `s VERIFIED`. To use an independently obtained verifier, pass `--checker /path/to/drat-trim`.

```sh
python3 verify.py
python3 check_end_drawing.py
```

To regenerate the DIMACS inputs from the mathematical descriptions, use CPython 3.12.16 and the pinned dependencies. `generate.py` constructs clauses without calling a SAT solver and checks the regenerated file hashes. The separate DRAT check can always use the supplied DIMACS files, including on machines with different Python or PySAT versions.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python generate.py --out regenerated
```

The original unsatisfiability traces were generated with CaDiCaL 1.9.5 via PySAT. The traces supplied here were trimmed and converted into binary DRAT with `drat-trim -l output.drat -C`, then compressed using XZ. The replay described above applies to the distributed traces. For the uncompressed binary proofs, the independent command on each pair of files is `drat-trim input.cnf proof.drat -i`. The license of the bundled proof checker appears at the top of its source. The checker was written by Marijn Heule and Nathan Wetzler. Its upstream repository is [drat-trim](https://github.com/marijnheule/drat-trim).

| Instance | Assumption refuted | Vertices after smoothing | Edges | Independent edge pairs | Switch rank | SAT variables | Clauses |
|---|---|---:|---:|---:|---:|---:|---:|
| E11 | cr(E) ≤ 11 | 12 | 33 | 374 | 242 | 59,120 | 118,621 |
| Q14 | cr(Q) ≤ 14 | 16 | 43 | 709 | 454 | 163,287 | 287,041 |

## What the inputs encode

The generator starts with the following explicit simple graphs. In E11 the labels 0–4 form the first K₅, 5–9 form the second, and 10 denotes the added vertex. The edges between the two copies are the five matching edges. Vertex 10 is adjacent to 5–9. The remaining vertex 11 is adjacent to 0, 5 and 10. This graph results from suppressing the degree-two leaf vertex of the first layer. In Q14 there are three copies with labels 0–4, 5–9 and 10–14, two matchings between consecutive copies, and vertex 15 adjacent to 0, 5 and 10. Here both degree-two end leaves have been suppressed. Smoothing preserves crossing number.

An optimal drawing may be taken to be good. Each Boolean variable for two independent edges then records both the existence of their crossing and its parity. A convex reference drawing puts the vertices on a circle in their numerical order. Its crossing vector has a 1 precisely at pairs whose endpoints alternate. A generic deformation from this reference to any other drawing can change the parity of independent edges only when an edge passes a nonincident vertex. Such a passage toggles the coordinates indexed by that edge paired with an edge incident to the vertex. Tangencies create or remove crossings in pairs. A triple crossing changes the order of crossings along edges and leaves pairwise parity unchanged. Thus every crossing vector of a good drawing lies in the resulting affine binary space. `reference_drawing()` selects a column basis over GF(2) by elimination while keeping the original independent switch vectors in the parity constraints. Membership is a necessary condition, which suffices for an UNSAT lower bound.

The following additional constraints hold in every such drawing, after relabeling the four non-root columns if needed.

1. Both graphs contain a K₇ subdivision with branch vertices 0, 5, 6, 7, 8, 9 and 10. Its paths are listed in `complete_minor_paths()`. The subdivision contributes at least 9 crossings. Within each of its K₆ subdivisions there are at least 3. Independent branch paths of each of its K₅ subdivisions have odd total crossing parity. This parity follows from a convex drawing of K₅ and invariance under switches. A switch of an edge across a third vertex affects the two edges from that vertex to the two remaining vertices. The same parity applies to subdivided paths by smoothing them, even if the resulting curves have incident-edge crossings or self-intersections.
2. Each K₅ layer contributes at least one internal crossing. Each consecutive K₅ □ P₁ prism contributes at least 6. The latter is the established K₅ product result, also reported in the five-vertex entries of Asiri et al., JGAA 30(2), 2026. A K₆ arises from either end K₅, the matching to the middle, and a star centered at any middle vertex. In E the added vertex supplies a further possible star. The equalities used are cr(K₅)=1, cr(K₆)=3, cr(K₇)=9 and cr(K₅ □ P₁)=6. [Asiri et al.](https://doi.org/10.7155/jgaa.v30i2.3112)
3. For any two vertex-disjoint graph cycles on three or four vertices, the total number of their mutual crossings is even. The clauses produced by `short_cycles()` only forbid exactly one. In a simple drawing a cycle can self-intersect, but intersections between two closed curves in the sphere still sum to zero modulo two.
4. Since the first K₅ contains an internal crossing, a permutation of its four non-root labels, applied to all layers, can move one crossed edge pair to either (01,23) or (12,34). The first case includes vertex 0 in a crossed edge, and the second uses all four non-root vertices. `generate.py` imposes a disjunction of those two representatives.
5. In Q delete the six edges of the K₄ on the four non-root vertices of either end layer. The remaining graph is a subdivision of E. Its crossings contribute at least 12 by the first certificate. Thus under the assumption of at most 14 crossings, at most two crossings can have an edge in the deleted K₄. Every internal crossing of the end K₅ touches that K₄ because the four edges omitted from it form a star. That K₅ contributes an odd positive number of crossings, hence exactly one. At most one of the two allowed crossings can therefore involve an edge of the K₄ and any edge outside its K₅. These three cardinality constraints are supplied explicitly.

The final cardinality constraint bounds the total number of crossing pairs. Each parity equation of at most five variables is encoded by forbidding wrong truth assignments. Longer K₅ parities use a chain of XOR equations. Cardinalities use PySAT's cardinality-network encoder and fresh variable IDs. The packaged proof establishes that no assignment satisfies the resulting clauses. `check_end_drawing.py` independently checks a full rotation system, counts planar faces and validates the opposite continuations at its twelve degree-four crossing vertices.

## File integrity

`SHA256SUMS` records hashes of the packaged inputs, proofs, verifier and scripts. `verify.py` also checks the uncompressed data. The SHA-256 hashes of the uncompressed files are as follows.

| File | SHA-256 |
|---|---|
| E11.cnf | `ff87fd08ac3813a8d942328806b47bdee49a7df8f15f8f7de96bd20ac3b93e1e` |
| E11.drat | `21a08c9a6f03b21dfc6c30bfe442e6338766da99aca658923317ea566cccfc28` |
| Q14.cnf | `7a073770e368228a79d70d5bdb3da90f12b7e95fe3479d5452e6ed9e37db1f5a` |
| Q14.drat | `6d431c40382142f67d231a65c50088d7dc02d94742b913112a420bb398d5ed08` |
