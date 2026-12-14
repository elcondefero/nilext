#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""nilext - usa tu movil Android como monitor extendido de tu PC (X11).

    nilext --list          lista ventanas
    nilext "Firefox"       envia esa ventana al movil
"""

import argparse
import io
import json
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import mss
from PIL import Image

FPS = 15
QUALITY = 70
PORT = 8000

state = {
    "win_id": None,
    "geom": (0, 0, 800, 600),
    "frame": None,
    "lock": threading.Lock(),
    "dev": "1080x2400",
}


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()


def adb(*args, timeout=15):
    r = subprocess.run(["adb", *args], capture_output=True, text=True, timeout=timeout)
    return r.stdout.strip()


def check_deps():
    for tool in ("adb", "xdotool", "wmctrl"):
        if not run(["which", tool]):
            sys.exit("[!] Falta %s. Instala: sudo apt install %s" % (tool, tool))


def list_windows():
    wins = []
    for line in run(["wmctrl", "-l"]).splitlines():
        parts = line.split(None, 3)
        if len(parts) == 4:
            wins.append((parts[0], parts[3]))
    return wins


def find_window(title):
    ids = run(["xdotool", "search", "--name", title]).splitlines()
    if not ids:
        sys.exit("[!] Ninguna ventana coincide con '%s'" % title)
    return ids[-1]


def get_geometry(win_id):
    out = run(["xdotool", "getwindowgeometry", "--shell", win_id])
    vals = dict(l.split("=", 1) for l in out.splitlines() if "=" in l)
    return (int(vals.get("X", 0)), int(vals.get("Y", 0)),
            int(vals.get("WIDTH", 800)), int(vals.get("HEIGHT", 600)))


def capture_loop():
    with mss.mss() as sct:
        while True:
            x, y, w, h = state["geom"]
            try:
                shot = sct.grab({"left": x, "top": y, "width": w, "height": h})
                img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
                try:
                    dw, dh = map(int, state["dev"].split("x"))
                    if dw > dh:
                        dw, dh = dh, dw
                    scale = dw / img.width
                    img = img.resize((dw, int(img.height * scale)), Image.LANCZOS)
                except Exception:
                    pass
                buf = io.BytesIO()
                img.save(buf, "JPEG", quality=QUALITY)
                with state["lock"]:
                    state["frame"] = buf.getvalue()
            except Exception:
                pass
            time.sleep(1.0 / FPS)


PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<title>nilext</title>
<style>
html,body{margin:0;height:100%;background:#000;overflow:hidden}
#v{width:100%;height:100%;object-fit:contain;touch-action:none}
#fs{position:fixed;bottom:12px;right:12px;padding:10px 16px;opacity:.6}
</style></head><body>
<img id="v" src="/stream">
<button id="fs">PANTALLA COMPLETA</button>
<script>
const v=document.getElementById('v');
document.getElementById('fs').onclick=()=>document.documentElement.requestFullscreen();
let busy=false;
function send(x,y){if(busy)return;busy=true;
fetch('/touch',{method:'POST',body:JSON.stringify({x:x,y:y})}).finally(()=>busy=false);}
v.addEventListener('pointerdown',e=>{const r=v.getBoundingClientRect();
send((e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height);});
v.onerror=()=>setTimeout(()=>{v.src='/stream?'+Date.now()},1500);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _reply(self, body, ctype="text/plain", status=200):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/stream"):
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.end_headers()
            last = None
            while True:
                with state["lock"]:
                    frame = state["frame"]
                if frame and frame is not last:
                    try:
                        self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                         + str(len(frame)).encode() + b"\r\n\r\n" + frame + b"\r\n")
                        self.wfile.flush()
                        last = frame
                    except (BrokenPipeError, ConnectionResetError):
                        return
                time.sleep(1.0 / FPS)
        elif self.path.startswith("/ping"):
            self._reply(b"ok")
        else:
            self._reply(PAGE.encode(), "text/html")

    def do_POST(self):
        if self.path.startswith("/touch"):
            n = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(n) or b"{}")
            gx, gy, gw, gh = state["geom"]
            x = gx + data.get("x", 0) * gw
            y = gy + data.get("y", 0) * gh
            run(["xdotool", "mousemove", str(int(x)), str(int(y)), "click", "1"])
            self._reply(b"ok")
        else:
            self.send_response(404)
            self.end_headers()


def setup_adb(port):
    devs = [l.split("\t")[0] for l in adb("devices").splitlines()[1:] if "\tdevice" in l]
    if not devs:
        sys.exit("[!] No hay movil conectado. Activa Depuracion USB y autoriza el PC.")
    print("[+] Movil detectado: %s" % devs[0])
    m = re.search(r"(\d+x\d+)", adb("shell", "wm", "size"))
    if m:
        state["dev"] = m.group(1)
    adb("reverse", "tcp:%d" % port, "tcp:%d" % port)
    print("[+] adb reverse listo")
    url = "http://localhost:%d" % port
    adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", url)
    print("[+] Navegador abierto en el movil: %s" % url)


def main():
    ap = argparse.ArgumentParser(prog="nilext",
                                 description="Movil como monitor extendido via adb")
    ap.add_argument("ventana", nargs="?", help="titulo de la ventana")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--port", type=int, default=PORT)
    args = ap.parse_args()

    check_deps()

    if args.list:
        for wid, name in list_windows():
            print("%s  %s" % (wid, name))
        return

    if args.ventana:
        state["win_id"] = find_window(args.ventana)
    else:
        wins = list_windows()
        if not wins:
            sys.exit("[!] No hay ventanas abiertas.")
        for i, (wid, name) in enumerate(wins):
            print("  [%d] %s" % (i, name))
        state["win_id"] = wins[int(input("Numero de ventana: "))][0]

    state["geom"] = get_geometry(state["win_id"])
    print("[+] Ventana %s en %s" % (state["win_id"], state["geom"]))

    setup_adb(args.port)
    threading.Thread(target=capture_loop, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print("[+] Streaming a %d fps. Ctrl+C para salir." % FPS)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n[+] Saliendo.")


if __name__ == "__main__":
    main()
