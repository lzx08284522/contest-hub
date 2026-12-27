import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import ssl
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parent
PRIVATE = ROOT / '.trace-private'
STOP = PRIVATE / 'stop.request'
OWNER = PRIVATE / 'web.pid'
HOST = os.environ.get('TRACE_BIND_HOST', '127.0.0.1')
SCHEME = 'https' if HOST != '127.0.0.1' and (PRIVATE / 'trace-lan.crt').exists() else 'http'
URL = f'{SCHEME}://{HOST}:8000/'
os.chdir(ROOT)


def check():
    try:
        context = ssl._create_unverified_context() if URL.startswith('https://') else None
        with urllib.request.urlopen(URL+'api/v1/health', timeout=2, context=context) as r:
            data = json.load(r)
        with urllib.request.urlopen(URL, timeout=2, context=context) as r:
            return data.get('service')=='Trace.' and b'flutter_bootstrap' in r.read()
    except (OSError, ValueError):
        return False


def load_services():
    from dotenv import dotenv_values
    allowed = {"TRACE_OPENROUTER_KEY", "TRACE_TEXT_MODEL", "TRACE_VISION_MODEL",
               "TRACE_GOOGLE_CLIENT_ID", "TRACE_GOOGLE_CLIENT_SECRET"}
    for name, value in dotenv_values(PRIVATE / "services.env", encoding="utf-8-sig", interpolate=False).items():
        if name in allowed and value:
            os.environ.setdefault(name, value)


def serve():
    load_services()
    import uvicorn
    from services.api.main import create_app
    app=create_app(generation_service=True)
    bind_host = os.environ.get('TRACE_BIND_HOST', '127.0.0.1')
    cert = PRIVATE / 'trace-lan.crt'
    key = PRIVATE / 'trace-lan.key'
    tls = {'ssl_certfile': str(cert), 'ssl_keyfile': str(key)} if bind_host != '127.0.0.1' and cert.exists() and key.exists() else {}
    server = uvicorn.Server(uvicorn.Config(app, host=bind_host, port=8000, access_log=False, **tls))
    pid = str(os.getpid())

    def watch():
        while not server.started:
            time.sleep(.1)
        OWNER.write_text(pid)
        while not server.should_exit:
            if STOP.exists() and STOP.read_text()==pid:
                server.should_exit = True
            time.sleep(.25)

    threading.Thread(target=watch, daemon=True).start()
    try:
        server.run()
    finally:
        if OWNER.exists() and OWNER.read_text()==pid:
            OWNER.unlink()


def control(action):
    if action=='serve':
        serve()
        return
    if action=='check':
        if not check():
            raise SystemExit('Trace. offline or unhealthy')
        print('Trace. OK', URL, URL+'docs')
        return
    if action in ('stop','restart'):
        if OWNER.exists():
            STOP.write_text(OWNER.read_text())
            for _ in range(80):
                if not OWNER.exists():
                    break
                time.sleep(.2)
        if check():
            raise SystemExit('Service still running. No process terminated.')
        if action=='stop':
            print('Trace. offline')
            return
    if action not in ('start','restart'):
        raise SystemExit('Expected start, stop, restart or check')
    if not check():
        for name in ('index.html','main.dart.js','flutter_bootstrap.js'):
            if not (ROOT/'apps/mobile/build/web'/name).is_file():
                raise SystemExit('Build first: .venv312/Scripts/python.exe build_trace.py')
        PRIVATE.mkdir(exist_ok=True)
        STOP.unlink(missing_ok=True)
        with (PRIVATE/'web.log').open('ab') as log:
            child_env = os.environ.copy()
            if '--lan' in sys.argv:
                child_env['TRACE_BIND_HOST'] = os.environ.get('TRACE_LAN_IP', '192.168.1.112')
            child = subprocess.Popen([sys.executable,__file__,'serve'], stdin=subprocess.DEVNULL,
                env=child_env,
                stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(60):
            if child.poll() is not None:
                raise SystemExit('Check port 8000 and .trace-private/web.log')
            if check():
                break
            time.sleep(.2)
        else:
            raise SystemExit('Health check failed')
    print('Trace. OK', URL)
    if '--no-browser' not in sys.argv:
        webbrowser.open(URL)


if __name__=='__main__':
    if '--lan' in sys.argv:
        os.environ['TRACE_BIND_HOST'] = os.environ.get('TRACE_LAN_IP', '192.168.1.112')
        HOST = os.environ['TRACE_BIND_HOST']
        SCHEME = 'https' if (PRIVATE / 'trace-lan.crt').exists() else 'http'
        URL = f'{SCHEME}://{HOST}:8000/'
    control(sys.argv[1])
