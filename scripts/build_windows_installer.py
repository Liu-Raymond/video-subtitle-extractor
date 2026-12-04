"""Build a self-contained Windows distribution from the tested local environment.

The small native launcher runs a private CPython distribution. Keeping Paddle
and its metadata in their normal layout avoids frozen-import and spawn issues.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import re

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.search(r'^VERSION = "([^"]+)"', (ROOT / 'backend' / 'config.py').read_text(encoding='utf-8'), re.M).group(1)


def ignore(path, names):
    skip = {'__pycache__', '.git', '.pytest_cache', 'tests', 'test', 'include',
            'PyInstaller', '_pyinstaller_hooks_contrib', 'pyinstaller', 'pip'}
    result = [name for name in names if name in skip or name.endswith(('.pyc', '.pyo'))]
    if Path(path).name == 'subfinder':
        result += [name for name in names if name in ('linux', 'macos')]
    # The application uses Qt Widgets, not the optional web browser engine.
    if 'PySide6' in Path(path).parts:
        result += [name for name in names if 'webengine' in name.lower()]
    return result


def copy(source, destination):
    print(f'Copying {source.name} -> {destination}', flush=True)
    shutil.copytree(source, destination, dirs_exist_ok=True, ignore=ignore)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage-only', action='store_true')
    parser.add_argument('--skip-stage', action='store_true')
    args = parser.parse_args()
    package = ROOT / 'dist' / 'VideoSubtitleExtractor-Raymond'
    app = package / 'app'
    runtime = package / 'runtime'
    app.mkdir(parents=True, exist_ok=True)
    runtime.mkdir(exist_ok=True)
    if not args.skip_stage:
        base = Path(sys.base_prefix)
        for folder in ('DLLs', 'Lib', 'tcl'):
            copy(base / folder, runtime / folder)
        for name in ('python.exe', 'pythonw.exe', 'python312.dll', 'python3.dll',
                     'vcruntime140.dll', 'vcruntime140_1.dll', 'LICENSE.txt'):
            source = base / name
            if not source.exists() and name.startswith('vcruntime'):
                source = ROOT / '.venv' / 'Lib' / 'site-packages' / 'PySide6' / name
            if source.exists():
                shutil.copy2(source, runtime / name)
            elif not name.startswith('vcruntime'):
                raise FileNotFoundError(source)
        copy(ROOT / '.venv' / 'Lib' / 'site-packages', runtime / 'Lib' / 'site-packages')
        for folder in ('backend', 'ui', 'design'):
            copy(ROOT / folder, app / folder)
        for name in ('gui.py', 'LICENSE', 'README.md'):
            shutil.copy2(ROOT / name, app / name)
        (app / 'scripts').mkdir(exist_ok=True)
        for name in ('verify_installed.py', 'check_runtime.py'):
            shutil.copy2(ROOT / 'scripts' / name, app / 'scripts' / name)
        (app / 'test').mkdir(exist_ok=True)
        sample = ROOT / 'validation-output' / 'sample-fast.mp4'
        if not sample.exists():
            raise RuntimeError('Run scripts/validate_extraction.py --mode fast first to create the offline verification sample')
        shutil.copy2(sample, app / 'test' / 'test_cn.mp4')
        # Do not ship machine-specific logs/settings created while testing VSF.
        for name in ('report.log', 'error.log', 'previous_video.inf'):
            candidate = app / 'backend' / 'subfinder' / 'windows' / name
            if candidate.exists():
                candidate.unlink()
        metadata = {'version': '2.3.0', 'python': sys.version, 'cuda': '12.9',
                    'source': 'https://github.com/Liu-Raymond/video-subtitle-extractor',
                    'data_directory': '%LOCALAPPDATA%/VideoSubtitleExtractor-Raymond'}
        (package / 'build-info.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    compiler = Path('C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe')
    subprocess.run([str(compiler), '/nologo', '/codepage:65001', '/target:winexe', '/platform:x64',
                    '/reference:System.Windows.Forms.dll',
                    '/win32icon:' + str(ROOT / 'design' / 'vse.ico'),
                    '/out:' + str(package / 'VideoSubtitleExtractor-Raymond.exe'),
                    str(ROOT / 'packaging' / 'windows' / 'Launcher.cs')], check=True)
    print('Native launcher compiled successfully', flush=True)
    if args.stage_only:
        return
    output = ROOT / 'installer_output'
    output.mkdir(exist_ok=True)
    subprocess.run([str(ROOT / '.tools' / 'inno' / 'ISCC.exe'),
                    '/DPackageDir=' + str(package), '/DOutputDir=' + str(output),
                    str(ROOT / 'packaging' / 'windows' / 'installer.iss')], check=True)


if __name__ == '__main__':
    main()
