"""Package only VSE code, models and video helper; reuse an external environment."""
import json
from pathlib import Path
import shutil
import subprocess

from build_windows_installer import ROOT, copy


def main():
    sample = ROOT / 'validation-output' / 'sample-fast.mp4'
    if not sample.exists():
        raise RuntimeError('Run scripts/validate_extraction.py --mode fast first to create the offline verification sample')
    package = ROOT / 'dist' / 'VideoSubtitleExtractor-Raymond-Core'
    app = package / 'app'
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
        'version': '2.3.0', 'variant': 'core', 'runtime_included': False,
        'source': 'https://github.com/Liu-Raymond/video-subtitle-extractor',
    }, indent=2), encoding='utf-8')
    compiler = 'C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    subprocess.run([compiler, '/nologo', '/codepage:65001', '/target:winexe', '/platform:x64',
                    '/reference:System.Windows.Forms.dll', '/win32icon:' + str(ROOT / 'design' / 'vse.ico'),
                    '/out:' + str(package / 'VideoSubtitleExtractor-Raymond.exe'),
                    str(ROOT / 'packaging' / 'windows' / 'Launcher.cs')], check=True)
    output = ROOT / 'installer_output_core'
    output.mkdir(exist_ok=True)
    subprocess.run([str(ROOT / '.tools' / 'inno' / 'ISCC.exe'),
                    '/DPackageDir=' + str(package), '/DOutputDir=' + str(output),
                    '/DOutputBaseName=VideoSubtitleExtractor-Raymond-2.3.0-Core-Setup',
                    '/DCorePackage=1', str(ROOT / 'packaging' / 'windows' / 'installer.iss')], check=True)


if __name__ == '__main__':
    main()
