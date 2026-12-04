"""Package only VSE code, models and video helper; reuse an external environment."""
import json
import hashlib
from pathlib import Path
import shutil
import subprocess

from build_windows_installer import ROOT, VERSION, copy


def main(stage_only=False):
    model_root = ROOT / 'backend' / 'models' / 'V6'
    manifest = json.loads((model_root / 'manifest.json').read_text(encoding='utf-8'))
    if set(manifest) != {'PP-OCRv6_small_det_infer', 'PP-OCRv6_small_rec_infer'}:
        raise RuntimeError('Core package must contain only PP-OCRv6 small')
    for model, metadata in manifest.items():
        for filename, expected in metadata['files'].items():
            path = model_root / model / filename
            if not path.is_file():
                raise RuntimeError('Missing v6 models. Run scripts/download_ocr_models.py before building.')
            with path.open('rb') as source:
                if hashlib.file_digest(source, 'sha256').hexdigest() != expected['sha256']:
                    raise RuntimeError(f'Model checksum mismatch: {path}')
    sample = ROOT / 'validation-output' / 'sample-fast.mp4'
    if not sample.exists():
        raise RuntimeError('Run scripts/validate_extraction.py --mode fast first to create the offline verification sample')
    package = ROOT / 'dist' / 'VideoSubtitleExtractor-Raymond-Core'
    app = package / 'app'
    staged_models = app / 'backend' / 'models'
    if staged_models.exists():
        for model in staged_models.glob('*/*'):
            if model.is_dir() and (model.parent.name != 'V6' or model.name not in manifest):
                raise RuntimeError(f'Remove obsolete staging model before building: {model}')
    app.mkdir(parents=True, exist_ok=True)
    for folder in ('backend', 'ui'):
        copy(ROOT / folder, app / folder)
    (app / 'design').mkdir(exist_ok=True)
    shutil.copy2(ROOT / 'design' / 'vse.ico', app / 'design' / 'vse.ico')
    for name in ('gui.py', 'LICENSE'):
        shutil.copy2(ROOT / name, app / name)
    (app / 'scripts').mkdir(exist_ok=True)
    for name in ('check_runtime.py', 'verify_installed.py'):
        shutil.copy2(ROOT / 'scripts' / name, app / 'scripts' / name)
    (app / 'test').mkdir(exist_ok=True)
    shutil.copy2(sample, app / 'test' / 'test_cn.mp4')
    for name in ('report.log', 'error.log', 'previous_video.inf'):
        path = app / 'backend' / 'subfinder' / 'windows' / name
        if path.exists():
            path.unlink()
    if (package / 'runtime').exists():
        raise RuntimeError('Core package must not contain a bundled runtime')
    (package / 'build-info.json').write_text(json.dumps({
        'version': VERSION, 'variant': 'gpu-core', 'runtime_included': False,
        'source': 'https://github.com/Liu-Raymond/video-subtitle-extractor',
    }, indent=2), encoding='utf-8')
    shutil.copy2(ROOT / 'docs' / 'GPU_SETUP.md', package / 'README_GPU.md')
    shutil.copy2(ROOT / 'requirements-windows-gpu-lock.txt', package / 'requirements-windows-gpu-lock.txt')
    compiler = 'C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    subprocess.run([compiler, '/nologo', '/codepage:65001', '/target:winexe', '/platform:x64',
                    '/reference:System.Windows.Forms.dll', '/win32icon:' + str(ROOT / 'design' / 'vse.ico'),
                    '/out:' + str(package / 'VideoSubtitleExtractor-Raymond.exe'),
                    str(ROOT / 'packaging' / 'windows' / 'Launcher.cs')], check=True)
    shutil.copy2(package / 'VideoSubtitleExtractor-Raymond.exe', ROOT / 'VideoSubtitleExtractor-Raymond.exe')
    if stage_only:
        return package
    output = ROOT / 'installer_output_core'
    output.mkdir(exist_ok=True)
    subprocess.run([str(ROOT / '.tools' / 'inno' / 'ISCC.exe'),
                    '/DPackageDir=' + str(package), '/DOutputDir=' + str(output),
                    '/DOutputBaseName=VideoSubtitleExtractor-Raymond-' + VERSION + '-GPU-Core-Setup',
                    '/DAppVersionNumber=' + VERSION,
                    '/DCorePackage=1', str(ROOT / 'packaging' / 'windows' / 'installer.iss')], check=True)


if __name__ == '__main__':
    main()
