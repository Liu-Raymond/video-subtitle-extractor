"""Split the offline installer below GitHub's 2 GiB asset limit and build WebSetup."""
import hashlib
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'installer_output'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--part-size-mib', type=int, default=None)
    args = parser.parse_args()
    installer = OUTPUT / 'VideoSubtitleExtractor-Raymond-2.3.0-GPU-Setup.exe'
    part_size = args.part_size_mib * 1024 * 1024 if args.part_size_mib else 1_900_000_000
    if not 1024 * 1024 <= part_size < 2 * 1024**3:
        raise ValueError('Release part size must be between 1 MiB and 2 GiB')
    installer_hash = hashlib.sha256()
    parts = []
    with installer.open('rb') as source:
        number = 1
        while source.tell() < installer.stat().st_size:
            name = f'VideoSubtitleExtractor-Raymond-2.3.0-GPU-data-{number}.bin'
            digest = hashlib.sha256()
            written = 0
            with (OUTPUT / name).open('wb') as destination:
                while written < part_size:
                    data = source.read(min(8 * 1024 * 1024, part_size - written))
                    if not data:
                        break
                    destination.write(data)
                    installer_hash.update(data)
                    digest.update(data)
                    written += len(data)
            parts.append({'name': name, 'sha256': digest.hexdigest(), 'size': written})
            number += 1
            print(f'Prepared {name}: {written:,} bytes', flush=True)
    manifest = {'installer': installer.name, 'sha256': installer_hash.hexdigest(),
                'size': installer.stat().st_size, 'parts': parts}
    (OUTPUT / 'installer-manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    template = (ROOT / 'packaging' / 'windows' / 'WebSetup.cs.in').read_text(encoding='utf-8')
    template = template.replace('@INSTALLER_HASH@', manifest['sha256'])
    template = template.replace('@PART_NAMES@', ', '.join(json.dumps(p['name']) for p in parts))
    template = template.replace('@PART_HASHES@', ', '.join(json.dumps(p['sha256']) for p in parts))
    template = template.replace('@PART_SIZES@', ', '.join(str(p['size']) + 'L' for p in parts))
    source = ROOT / 'build' / 'WebSetup.cs'
    source.write_text(template, encoding='utf-8-sig')
    web = OUTPUT / 'VideoSubtitleExtractor-Raymond-2.3.0-GPU-WebSetup.exe'
    subprocess.run(['C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe',
                    '/nologo', '/target:winexe', '/platform:x64', '/reference:System.Windows.Forms.dll',
                    '/win32icon:' + str(ROOT / 'design' / 'vse.ico'),
                    '/out:' + str(web), str(source)], check=True)
    checksums = [(manifest['sha256'], installer.name)]
    checksums += [(p['sha256'], p['name']) for p in parts]
    checksums += [(hashlib.sha256(web.read_bytes()).hexdigest(), web.name)]
    (OUTPUT / 'SHA256SUMS.txt').write_text(''.join(f'{sha}  {name}\n' for sha, name in checksums), encoding='utf-8')
    print('WebSetup compiled; all release assets fit GitHub limits', flush=True)


if __name__ == '__main__':
    main()
