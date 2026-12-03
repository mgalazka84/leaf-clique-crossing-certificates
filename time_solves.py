"""Time fresh CaDiCaL solves of the distributed formulas with proof logging."""

from hashlib import sha256
import lzma
from pathlib import Path
from platform import python_version
from time import perf_counter, process_time

import pysat
from pysat.formula import CNF
from pysat.solvers import Cadical195

from verify import CASES


def main():
    directory = Path(__file__).resolve().parent
    print("PySAT", pysat.__version__, "CPython", python_version(), flush=True)
    for name, (expected, _) in CASES.items():
        data = lzma.decompress((directory / f"{name}.cnf.xz").read_bytes())
        digest = sha256(data).hexdigest()
        if digest != expected:
            raise ValueError(f"{name}: unexpected DIMACS hash {digest}")
        print(name, "input SHA-256", digest, flush=True)
        cnf = CNF(from_string=data.decode("ascii"))
        with Cadical195(bootstrap_with=cnf.clauses, with_proof=True) as solver:
            start_wall = perf_counter()
            start_cpu = process_time()
            result = solver.solve()
            wall = perf_counter() - start_wall
            cpu = process_time() - start_cpu
            if result is not False:
                raise RuntimeError(f"{name}: expected UNSAT, got {result}")
            print(name, "UNSAT", f"wall={wall:.3f}s cpu={cpu:.3f}s",
                  solver.accum_stats(), flush=True)


if __name__ == "__main__":
    main()
