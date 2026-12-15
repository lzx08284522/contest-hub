"""Stage sources in an ASCII directory to avoid Windows impellerc's Unicode path crash."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
APP = ROOT / "apps/mobile"
CACHE = ROOT / ".ai_cache"


def build():
    env = dict(os.environ, CI="true", FLUTTER_SUPPRESS_ANALYTICS="true")
    work = APP
    if os.name == "nt":
        stage = Path(tempfile.gettempdir())/"trace-mobile-8659d68"
        work = stage/"app"
        work.mkdir(exist_ok=True,parents=True)
        if not str(work).isascii() or work.resolve()!=work:
            raise RuntimeError("Expected an ASCII temporary build directory")
        for name in ("sdk","pub"):
            src,link = CACHE/name,stage/name
            if not link.exists():
                subprocess.run(["powershell.exe","-NoProfile","-Command",
                                "New-Item -ItemType Junction -Path $env:TRACE_LINK -Target $env:TRACE_SRC | Out-Null"],
                               env=dict(env,TRACE_LINK=str(link),TRACE_SRC=str(src)),check=True)
            if not link.samefile(src):
                raise RuntimeError("Unexpected SDK path")
        for name in ("lib","web","test","fonts"):
            shutil.copytree(APP/name,work/name,dirs_exist_ok=True)
        for name in ("pubspec.yaml","pubspec.lock","analysis_options.yaml"):
            shutil.copyfile(APP/name,work/name)
        env.update(PUB_CACHE=str(stage/"pub"),FLUTTER_ROOT=str(stage/"sdk/flutter"))
        env["PATH"]=str(stage/"sdk/flutter/bin")+os.pathsep+env["PATH"]

    def run(cmd):
        args=cmd.split()
        args[0]=shutil.which(args[0],path=env["PATH"]) or args[0]
        subprocess.run(args,cwd=work,env=env,check=True)

    run("flutter pub get")
    run("dart analyze lib test")
    run("flutter test --no-pub --reporter expanded")
    run("flutter build web --no-pub --no-web-resources-cdn --no-wasm-dry-run")
    import hashlib, json
    web=work/"build/web"
    public=["/"]
    digest=hashlib.sha256()
    for file in sorted(web.rglob("*")):
        if not file.is_file():
            continue
        name=file.relative_to(web).as_posix()
        if name in {"index.html","flutter_bootstrap.js","main.dart.js","manifest.json","favicon.png","version.json"} or (
            name.startswith(("assets/","icons/","canvaskit/")) and not name.endswith(".map") and "skwasm" not in name):
            public.append("/"+name)
            digest.update(name.encode())
            digest.update(file.read_bytes())
    template=(APP/"web/shell.js").read_text("utf-8-sig")
    digest.update(template.encode())
    (web/"shell.js").write_text(template.replace("BUILD_HASH",digest.hexdigest()[:16]).replace("PUBLIC_PATHS",json.dumps(public)),"utf8")
    if work!=APP:
        shutil.copytree(work/"build/web",APP/"build/web",dirs_exist_ok=True)


if __name__=="__main__":
    build()
