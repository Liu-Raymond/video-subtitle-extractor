"""Build an offline CPU edition without copying any GPU framework libraries."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import zipfile

from build_core_installer import main as stage_core
from build_windows_installer import ROOT, VERSION, copy, ignore


def cpu_ignore(path, names):
    skipped = ignore(path, names)
    if Path(path).name == 'Lib':
        skipped += [name for name in names if name == 'site-packages']
    if Path(path).name == 'site-packages':
        skipped += [name for name in names if name.lower() == 'paddle'
                    or name.lower().startswith(('nvidia', 'paddlepaddle', 'pyinstaller', '_pyinstaller'))]
    return skipped


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--runtime-source', type=Path, default=ROOT / 'runtime')
    parser.add_argument('--wheel', type=Path, required=True)
    parser.add_argument('--reuse-runtime', action='store_true')
    parser.add_argument('--stage-only', action='store_true')
    args = parser.parse_args()
    source = args.runtime_source.resolve()
    core = stage_core(stage_only=True)
    package = ROOT / 'dist' / 'VideoSubtitleExtractor-Raymond-CPU'
    app = package / 'app'
    copy(core / 'app', app)
    (app / 'test').mkdir(exist_ok=True)
    shutil.copy2(core / 'app' / 'test' / 'test_cn.mp4', app / 'test' / 'test_cn.mp4')
    runtime = package / 'runtime'
    if runtime.exists() and not args.reuse_runtime:
        raise RuntimeError('CPU runtime already staged; use a fresh staging directory to avoid stale GPU files')
    packages = runtime / 'Lib' / 'site-packages'
    wheel = args.wheel.resolve()
    if not runtime.exists():
        runtime.mkdir(parents=True)
        for name in ('DLLs', 'Lib', 'tcl'):
            if (source / name).exists():
                shutil.copytree(source / name, runtime / name, ignore=cpu_ignore)
        for path in source.iterdir():
            if path.is_file():
                shutil.copy2(path, runtime / path.name)
        shutil.copytree(source / 'Lib' / 'site-packages', packages, ignore=cpu_ignore)
        with zipfile.ZipFile(wheel) as archive:
            allowed = {'paddle', 'paddlepaddle-3.3.0.dist-info'}
            for name in archive.namelist():
                if name.split('/')[0] not in allowed or '..' in Path(name).parts or Path(name).is_absolute():
                    raise RuntimeError('Unexpected CPU wheel content')
            archive.extractall(packages)
    elif not (packages / 'paddlepaddle-3.3.0.dist-info').is_dir():
        raise RuntimeError('Staged runtime is not the expected CPU environment')
    # Make the C++ runtime available even when Paddle is imported before Qt.
    # Preserve the CPython distribution's newer vcruntime DLLs if already present.
    for path in (packages / 'PySide6').glob('*.dll'):
        if path.name.lower().startswith(('msvcp', 'concrt', 'vcomp', 'vcruntime')):
            if not (runtime / path.name).exists():
                shutil.copy2(path, runtime / path.name)
    if (packages / 'nvidia').exists() or list(packages.glob('paddlepaddle_gpu-*.dist-info')):
        raise RuntimeError('GPU libraries unexpectedly included in CPU runtime')
    subprocess.run([str(runtime / 'python.exe'), str(app / 'scripts' / 'check_runtime.py')], check=True)
    subprocess.run([str(runtime / 'python.exe'), '-c',
                    'import paddle; assert not paddle.is_compiled_with_cuda(); print("Verified CPU-only Paddle", paddle.__version__)'], check=True)
    with wheel.open('rb') as handle:
        wheel_sha = hashlib.file_digest(handle, 'sha256').hexdigest()
    (package / 'build-info.json').write_text(json.dumps({
        'version': VERSION, 'variant': 'cpu', 'runtime_included': True,
        'paddle': '3.3.0', 'cpu_wheel_sha256': wheel_sha,
    }, indent=2), encoding='utf-8')
    (package / 'README_CPU.md').write_text(
        '# CPU 完整版\n\n已内置 Python、CPU Paddle 和 PP-OCRv6 small。'
        '直接运行 VideoSubtitleExtractor-Raymond.exe，无需安装外部环境。'
        '该版本不提供 GPU OCR；需要 GPU 时使用 GPU 小包及其环境配置说明。\n', encoding='utf-8')
    compiler = 'C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    subprocess.run([compiler, '/nologo', '/codepage:65001', '/define:BUNDLED_CPU', '/target:winexe', '/platform:x64',
                    '/reference:System.Windows.Forms.dll', '/win32icon:' + str(ROOT / 'design' / 'vse.ico'),
                    '/out:' + str(package / 'VideoSubtitleExtractor-Raymond.exe'),
                    str(ROOT / 'packaging' / 'windows' / 'Launcher.cs')], check=True)
    if args.stage_only:
        return
    output = ROOT / 'installer_output'
    output.mkdir(exist_ok=True)
    subprocess.run([str(ROOT / '.tools' / 'inno' / 'ISCC.exe'), '/DPackageDir=' + str(package),
                    '/DOutputDir=' + str(output), '/DCpuPackage=1', '/DAppVersionNumber=' + VERSION,
                    '/DOutputBaseName=VideoSubtitleExtractor-Raymond-' + VERSION + '-CPU-Setup',
                    str(ROOT / 'packaging' / 'windows' / 'installer.iss')], check=True)


if __name__ == '__main__':
    main()
