"""Exercise WebSetup download, resume, hash validation and assembly on localhost."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import threading

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = ROOT / 'build' / 'web-setup-test'
    output.mkdir(parents=True, exist_ok=True)
    cache = output / 'cache'
    cache.mkdir(exist_ok=True)
    payload = b'VSE verified installer payload\n' * 150_000
    parts = {'test-part-1.bin': payload[:2_500_000], 'test-part-2.bin': payload[2_500_000:]}
    resumed = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            data = parts[self.path.lstrip('/')]
            offset = int(self.headers.get('Range', 'bytes=0-').split('=')[1].split('-')[0])
            resumed.append(offset)
            self.send_response(206 if offset else 200)
            self.send_header('Content-Length', str(len(data) - offset))
            if offset:
                self.send_header('Content-Range', f'bytes {offset}-{len(data)-1}/{len(data)}')
            self.end_headers()
            self.wfile.write(data[offset:])

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        source = (ROOT / 'packaging/windows/WebSetup.cs.in').read_text(encoding='utf-8')
        source = source.replace('@INSTALLER_HASH@', hashlib.sha256(payload).hexdigest())
        source = source.replace('@PART_NAMES@', ', '.join(json.dumps(name) for name in parts))
        source = source.replace('@PART_HASHES@', ', '.join(json.dumps(hashlib.sha256(data).hexdigest()) for data in parts.values()))
        source = source.replace('@PART_SIZES@', ', '.join(str(len(data)) + 'L' for data in parts.values()))
        source = source.replace('https://github.com/Liu-Raymond/video-subtitle-extractor/releases/download/v2.3.0/',
                                f'http://127.0.0.1:{server.server_port}/')
        cs = output / 'TestWebSetup.cs'
        cs.write_text(source, encoding='utf-8-sig')
        exe = output / 'TestWebSetup.exe'
        subprocess.run(['C:/Windows/Microsoft.NET/Framework64/v4.0.30319/csc.exe', '/nologo',
                        '/target:winexe', '/reference:System.Windows.Forms.dll', '/out:' + str(exe), str(cs)], check=True)
        installer = cache / 'VideoSubtitleExtractor-Raymond-2.3.0-GPU-Setup.exe'
        if installer.exists():
            installer.unlink()
        (cache / 'test-part-1.bin').write_bytes(parts['test-part-1.bin'][:1000])
        (cache / 'test-part-2.bin').write_bytes(b'x' * len(parts['test-part-2.bin']))
        env = dict(os.environ, VSE_DOWNLOAD_CACHE=str(cache))
        subprocess.run([str(exe), '--verify-only'], env=env, check=True, timeout=60)
        assert installer.read_bytes() == payload
        assert 1000 in resumed, 'Partial download was not resumed'
        assert not list(cache.glob('test-part-*.bin')), 'Verified parts were not cleaned up'
        print('WebSetup HTTP download, resume, corrupt-cache recovery and SHA256 assembly passed')
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    main()
