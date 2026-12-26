"""Lets a built app update itself twice on this system: from an older version to the new one, and from the new one to itself.

  python3 tools/update_test.py <folder of the older app> <folder of the new app>

Works in copies. A small server on this computer plays GitHub: the first two apps that ask hear of a newer version, the third does not. In the end the
files must be those of the new app, and it must be running. build.yml does this before a release, with the latest release as the older app.
"""
import hashlib
import http.server
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time

SYSTEM = {"Darwin": "macOS", "Windows": "Windows", "Linux": "Linux"}[platform.system()]
PROGRAM = {"macOS": "Sea Legends.app/Contents/MacOS/Sea Legends", "Windows": "SeaLegends.exe", "Linux": "SeaLegends.x86_64"}[SYSTEM]
FILE = "SeaLegends-v9.9.9" + {"macOS": "-macOS-universal.zip", "Windows": "-Windows-x64.zip", "Linux": "-Linux-x64.tar.gz"}[SYSTEM]
LONGEST = 420  # seconds for everything; a machine without a graphics card is slow


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for part in iter(lambda: f.read(1 << 20), b""):
            h.update(part)
    return h.hexdigest()


def files(folder: str) -> dict[str, str]:
    """Every file with its SHA-256, without the folder in which an update is prepared."""
    found = {}
    for place, folders, names in os.walk(folder):
        folders[:] = [f for f in folders if f != ".sealegends-update"]
        for name in names:
            path = os.path.join(place, name)
            found[os.path.relpath(path, folder)] = sha256(path)
    return found


def pack(folder: str, into: str) -> None:
    if SYSTEM == "macOS":
        subprocess.run(["ditto", "-c", "-k", "--norsrc", "--noextattr", "--noqtn", folder, into], check=True)
    elif SYSTEM == "Windows":
        shutil.make_archive(into.removesuffix(".zip"), "zip", folder)
    else:
        with tarfile.open(into, "w:gz", compresslevel=1) as t:
            for name in sorted(os.listdir(folder)):
                t.add(os.path.join(folder, name), name)


def running() -> bool:
    if SYSTEM == "Windows":
        return PROGRAM in subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {PROGRAM}"], capture_output=True, text=True).stdout
    return subprocess.run(["pgrep", "-f", work], capture_output=True).returncode == 0


def stop() -> None:
    if SYSTEM == "Windows":
        subprocess.run(["taskkill", "/F", "/IM", PROGRAM], capture_output=True)
    else:
        subprocess.run(["pkill", "-f", work], capture_output=True)


older, newer = map(os.path.abspath, sys.argv[1:3])
work = tempfile.mkdtemp(prefix="sealegends-update-test-")
app = os.path.join(work, "app")
shutil.copytree(older, app, symlinks=True)
wanted = files(newer)
pack(newer, os.path.join(work, FILE))
digest, size = sha256(os.path.join(work, FILE)), os.path.getsize(os.path.join(work, FILE))
asked = 0


class GitHub(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        global asked
        if self.path == "/latest.json":
            asked += 1
            print(f"{time.time() - start:5.0f} s  app {asked} asks for the latest version", flush=True)
            asset = {"name": FILE, "size": size, "digest": "sha256:" + digest, "browser_download_url": f"{address}/{FILE}"}
            body = json.dumps({"tag_name": "v9.9.9" if asked < 3 else "v0.0.1", "body": "A test.", "assets": [asset]}).encode()
            self.answer(len(body))
            self.wfile.write(body)
        elif self.path == "/" + FILE:
            print(f"{time.time() - start:5.0f} s  and downloads it", flush=True)
            self.answer(size)
            with open(os.path.join(work, FILE), "rb") as f:
                shutil.copyfileobj(f, self.wfile)
        else:
            self.send_error(404)

    def answer(self, length: int) -> None:
        self.send_response(200)
        self.send_header("Content-Length", str(length))
        self.end_headers()

    def log_message(self, *_args) -> None:
        pass


server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), GitHub)
address = f"http://127.0.0.1:{server.server_port}"
threading.Thread(target=server.serve_forever, daemon=True).start()
start = time.time()
if SYSTEM != "Windows":
    os.chmod(os.path.join(app, PROGRAM), 0o755)
first = {name: digest_ for name, digest_ in files(app).items() if wanted.get(name) != digest_}
print(f"{SYSTEM}: the older app has {len(first)} other files: {', '.join(sorted(first)[:6])}", flush=True)
log = open(os.path.join(work, "log"), "w")
subprocess.Popen([os.path.join(app, PROGRAM), "--", f"--data={os.path.join(work, 'data')}", f"--update-test={address}/latest.json"], stdout=log, stderr=log)
while asked < 3 and time.time() - start < LONGEST:
    time.sleep(1)
time.sleep(10)

problems = []
if asked < 3:
    problems.append(f"only {asked} apps have started, not 3")
elif not running():
    problems.append("the new app is not running")
stop()
time.sleep(3)
there = files(app)
problems += [f"{name}: {'is missing' if name not in there else 'is not the new one'}" for name in wanted if there.get(name) != wanted[name]]
problems += [f"{name}: left over" for name in there if name not in wanted]
if os.path.exists(os.path.join(app, ".sealegends-update")):
    print("the folder of the update is still there; the next start removes it")
with open(os.path.join(work, "log")) as f:
    print(f.read().strip()[-1500:])
print("\n".join("FAILED  " + p for p in problems) or "ok      updated twice, and running")
shutil.rmtree(work, ignore_errors=True)
sys.exit(len(problems) > 0)
