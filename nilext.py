#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
nilext - usa tu movil Android como monitor extendido de tu PC (Linux/X11).

    nilext --list                lista ventanas disponibles
    nilext "Firefox"             manda esa ventana al movil
    nilext --port 9000           cambia el puerto

Requisitos: adb (android-tools-adb), xdotool, wmctrl, mss, pillow.
El movil ve la ventana por http://localhost:PUERTO (adb reverse).
Los toques en el movil se inyectan como clics en la ventana del PC.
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
QUALITY = 70          # calidad JPEG del stream
PORT = 8000

state = {
    "win_id": None,
    "geom": (0, 0, 800, 600),   # x, y, w, h en el PC
    "frame": None,              # bytes JPEG del ultimo frame
    "lock": threading.Lock(),
    "dev": "1080x2400",         # resolucion del movil
}


# ------------------------------------------------------------- utilidades
def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()


def adb(*args, timeout=15):
    r = subprocess.run(["adb", *args], capture_output=True, text=True, timeout=timeout)
    return r.stdout.strip()


def check_deps():
    for tool in ("adb", "xdotool"):
        if not run(["which", tool]):
            sys.exit(f"[!] Falta {tool}. Instala: sudo apt install {tool}")


# ------------------------------------------------------------- ventanas X11
def list_windows():
    out = run(["wmctrl", "-l"])
    wins = []
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) == 4:
            wins.append((parts[0], parts[3]))
    return wins


def find_window(title):
    out = run(["xdotool", "search", "--name", title])
    ids = out.splitlines()
    if not ids:
        sys.exit(f"[!] Ninguna ventana coincide con '{title}'")
    return ids[-1]


def get_geometry(win_id):
    out = run(["xdotool", "getwindowgeometry", "--shell", win_id])
    vals = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
    return (int(vals.get("X", 0)), int(vals.get("Y", 0)),
            int(vals.get("WIDTH", 800)), int(vals.get("HEIGHT", 600)))


# ------------------------------------------------------------ captura
def capture_loop():
    with mss.mss() as sct:
        while True:
            x, y, w, h = state["geom"]
            try:
                shot = sct.grab({"left": x, "top": y, "width": w, "height": h})
                img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
                # escala al ancho del movil para ahorrar ancho de banda
                try:
                    dw, dh = map(int, state["dev"].split("x"))
                    if dw > dh:                       # movil en horizontal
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


# ------------------------------------------------------------ servidor web
PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,
user-scalable=no"><title>nilext</title>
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
function send(x,y){ if(busy)return; busy=true;
  fetch('/touch',{method:'POST',body:JSON.stringify({x:x,y:y})}).finally(()=>busy=false);}
v.addEventListener('pointerdown',e=>{const r=v.getBoundingClientRect();
  send((e.clientX-r.left)/r.width,(e.clientY-r.top)/r.height);});
v.onerror=()=>setTimeout(()=>{v.src='/stream?'+Date.now()},1500);
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # silencia el log
        pass

    def _reply(self, body, ctype="text/html", status=200):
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
            last = object()
            while self.connection and not self.wfile.closed:
                with state["lock"]:
                    frame = state["frame"]
                if frame and frame is not last:
                    try:
                        self.wfile.write(
                            b"--frame\r\nContent-Type: image/jpeg\r\n"
                            + f"Content-Length: {len(frame)}\r\n\r\n".encode()
                            + frame + b"\r\n")
                        self.wfile.flush()
                        last = frame
                    except (BrokenPipeError, ConnectionResetError):
                        return
                time.sleep(1.0 / FPS)
        elif self.path.startswith("/ping"):
            self._reply(b"ok", "text/plain")
        else:
            self._reply(PAGE.encode())

    def do_POST(self):
        if self.path.startswith("/touch"):
            n = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(n) or "{}")
            x, y = state["geom"][0] + data.get("x", 0) * state["geom"][2], \
                   state["geom"][1] + data.get("y", 0) * state["geom"][3]
            run(["xdotool", "mousemove", str(int(x)), str(int(y)), "click", "1"])
            self._reply(b"ok", "text/plain")
        else:
            self.send_response(404)
            self.end_headers()


# ------------------------------------------------------------ adb / movil
def setup_adb(port):
    devs = [l.split("\t")[0] for l in adb("devices").splitlines()[1:] if "\tdevice" in l]
    if not devs:
        sys.exit("[!] No hay movil conectado. Activa 'Depuracion USB' y autoriza el PC.")
    print(f"[+] Movil detectado: {devs[0]}")

    out = adb("shell", "wm", "size")
    m = re.search(r"(\d+x\d+)", out)
    if m:
        state["dev"] = m.group(1)

    adb("reverse", f"tcp:{port}", f"tcp:{port}")
    print(f"[+] adb reverse listo: movil -> localhost:{port}")

    url = f"http://localhost:{port}"
    # abre el navegador del movil ya apuntando a la ventana
    adb("shell", "am", "start", "-a", "android.intent.action.VIEW", "-d", url)
    print(f"[+] Navegador abierto en el movil: {url}")
    print("[i] Toca 'PANTALLA COMPLETA' en el movil y rota a horizontal.")


# ------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(prog="nilext",
        description="Movil como monitor extendido de tu PC via adb")
    ap.add_argument("ventana", nargs="?", help="titulo de la ventana a compartir")
    ap.add_argument("--list", action="store_true", help="listar ventanas")
    ap.add_argument("--port", type=int, default=PORT)
    args = ap.parse_args()

    check_deps()

    if args.list:
        for wid, name in list_windows():
            print(f"{wid}  {name}")
        return

    win = args.ventana or sys.argv[0]
    if not args.ventana:
        wins = list_windows()
        if not wins:
            sys.exit("[!] No hay ventanas abiertas.")
        print("Ventanas disponibles:")
        for i, (wid, name) in enumerate(wins):
            print(f"  [{i}] {name}")
        idx = int(input("Numero de ventana: "))
        state["win_id"], title = wins[idx]
    else:
        state["win_id"] = find_window(args.ventana)

    state["geom"] = get_geometry(state["win_id"])
    print(f"[+] Ventana {state['win_id']} en {state['geom']}")

    setup_adb(args.port)

    threading.Thread(target=capture_loop, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"[+] Streaming a {FPS} fps. Ctrl+C para salir.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n[+] Saliendo.")


if __name__ == "__main__":
    main()
