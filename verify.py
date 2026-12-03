"""Check both archived binary DRAT certificates with the bundled independent C verifier."""

import argparse
import hashlib
import lzma
from pathlib import Path
import shutil
import subprocess
import tempfile


CASES = {
    'E11': ('ff87fd08ac3813a8d942328806b47bdee49a7df8f15f8f7de96bd20ac3b93e1e',
            '21a08c9a6f03b21dfc6c30bfe442e6338766da99aca658923317ea566cccfc28'),
    'Q14': ('7a073770e368228a79d70d5bdb3da90f12b7e95fe3479d5452e6ed9e37db1f5a',
            '6d431c40382142f67d231a65c50088d7dc02d94742b913112a420bb398d5ed08'),
}


def decompress(archive, target, digest):
    with lzma.open(archive, 'rb') as source, target.open('wb') as output:
        shutil.copyfileobj(source, output)
    with target.open('rb') as contents:
        actual = hashlib.file_digest(contents, 'sha256').hexdigest()
    if actual != digest:
        raise ValueError(f'Checksum failed for {target.name}: {actual}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cc', default='cc', help='C compiler (default cc)')
    parser.add_argument('--checker', type=Path, help='existing drat-trim executable')
    parser.add_argument('case', nargs='?', choices=(*CASES, 'both'), default='both')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as workdir:
        temp = Path(workdir)
        executable = args.checker.resolve() if args.checker else temp / 'drat-trim'
        if not args.checker:
            subprocess.run([args.cc, '-O2', str(root / 'drat-trim.c'), '-o', str(executable)], check=True)
        for name in CASES if args.case == 'both' else (args.case,):
            formula, proof = temp / f'{name}.cnf', temp / f'{name}.drat'
            for path, digest in zip([formula, proof], CASES[name]):
                decompress(root / f'{path.name}.xz', path, digest)
            result = subprocess.run([str(executable), str(formula), str(proof), '-i', '-w'],
                                    check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True)
            if not any(line.strip() == 's VERIFIED' for line in result.stdout.splitlines()):
                raise RuntimeError(f'{name} failed: {result.stdout[-500:]}')
            for line in result.stdout.splitlines():
                if 'resolution steps' in line or line.strip() == 's VERIFIED':
                    print(name, line.strip(), flush=True)


if __name__ == '__main__':
    main()
