"""Download independent PP-OCRv6 Paddle inference models from the official host."""
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = 'https://paddle-model-ecology.bj.bcebos.com/paddlex/official_inference_model/paddle3.0.0/'


def main():
    target = ROOT / 'backend' / 'models' / 'V6'
    target.mkdir(parents=True, exist_ok=True)
    manifest_path = target / 'manifest.json'
    expected = json.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.exists() else {}
    manifest = {}
    for size in ('small', 'medium'):
        for task in ('det', 'rec'):
            name = f'PP-OCRv6_{size}_{task}_infer'
            destination = target / name
            url = BASE_URL + name + '.tar'
            if not (destination / 'inference.json').is_file():
                with tempfile.TemporaryDirectory(prefix='vse-model-') as temporary:
                    staging = Path(temporary)
                    archive = staging / 'model.tar'
                    print(f'Downloading {name} from the official Paddle host', flush=True)
                    with urllib.request.urlopen(url, timeout=90) as response, archive.open('wb') as out:
                        shutil.copyfileobj(response, out)
                    with tarfile.open(archive) as package:
                        package.extractall(staging / 'extracted', filter='data')
                    candidates = list((staging / 'extracted').rglob('inference.json'))
                    if len(candidates) != 1:
                        raise RuntimeError(f'Unexpected archive layout: {name}')
                    source = candidates[0].parent
                    for required in ('inference.json', 'inference.pdiparams', 'inference.yml'):
                        if not (source / required).is_file():
                            raise RuntimeError(f'Missing model file: {name}/{required}')
                    shutil.copytree(source, destination, dirs_exist_ok=True)
            files = {}
            for path in destination.rglob('*'):
                if path.is_file():
                    with path.open('rb') as source:
                        digest = hashlib.file_digest(source, 'sha256').hexdigest()
                    files[str(path.relative_to(destination)).replace('\\', '/')] = {
                        'bytes': path.stat().st_size, 'sha256': digest,
                    }
            manifest[name] = {'source': url, 'files': files}
            if name in expected and manifest[name] != expected[name]:
                raise RuntimeError(f'Model checksum mismatch: {name}; model files differ from the checked-in manifest')
            print(f'{name}: {sum(f["bytes"] for f in files.values()) / 1024**2:.1f} MiB ready', flush=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
