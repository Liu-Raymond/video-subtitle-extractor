"""Ensure CI ships the same GPU binaries/models that were tested locally."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    data = path.read_bytes()
    if path.suffix in ('.json', '.yml', '.yaml'):
        data = data.replace(b'\r\n', b'\n')
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    fixture = ROOT / 'packaging' / 'windows' / 'gpu-runtime-sha256.json'
    if args.record:
        packages = ROOT / '.venv' / 'Lib' / 'site-packages'
        files = []
        for folder in ('paddle', 'nvidia'):
            files += [p for p in (packages / folder).rglob('*') if p.suffix in ('.dll', '.pyd')]
        hashes = {'packages/' + p.relative_to(packages).as_posix(): digest(p) for p in files}
        hashes.update({'models/' + p.relative_to(ROOT / 'backend' / 'models').as_posix(): digest(p)
                       for p in (ROOT / 'backend' / 'models').rglob('inference.*')})
        fixture.write_text(json.dumps(hashes, indent=2), encoding='utf-8')
        print('Recorded', len(hashes), 'GPU runtime and model hashes')
        return
    package = ROOT / 'dist' / 'VideoSubtitleExtractor-Raymond'
    hashes = json.loads(fixture.read_text(encoding='utf-8'))
    for name, expected in hashes.items():
        relative = Path(*name.split('/')[1:])
        path = package / 'runtime' / 'Lib' / 'site-packages' / relative if name.startswith('packages/') else package / 'app' / 'backend' / 'models' / relative
        actual = digest(path)
        if actual != expected:
            raise RuntimeError(f'Runtime differs from locally verified build: {name}')
    print('All', len(hashes), 'GPU runtime/model hashes match the locally GPU-tested build')


if __name__ == '__main__':
    main()
