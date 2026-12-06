#!/usr/bin/env python3
"""
Touch Cursor receiver (minimal)

Serves index.html to your phone and turns its touch messages into real
mouse movement, clicks, scrolling and key presses on this computer.

Setup:
    pip install aiohttp pynput qrcode
    (qrcode is optional - it only draws the QR code in the terminal)

Run:
    python receiver.py
    python receiver.py --port 8765 --token mysecret

Then open the printed link on your phone (same Wi-Fi, or USB tethering).
"""
import argparse
import json
import secrets
import socket
from pathlib import Path

from aiohttp import web, WSMsgType
from pynput.keyboard import Controller as Keyboard, Key
from pynput.mouse import Button, Controller as Mouse

HERE = Path(__file__).resolve().parent
STATE_FILE = HERE / "touch-cursor-state.json"   # presets / layouts saved from the phone
mouse = Mouse()
keyboard = Keyboard()

BUTTONS = {"left": Button.left, "right": Button.right, "middle": Button.middle}
held_buttons = set()
held_keys = set()


def resolve_key(name):
    """'a' -> 'a', 'shift' -> Key.shift, 'f5' -> Key.f5. Returns None if unknown."""
    name = name.strip()
    if not name:
        return None
    if len(name) == 1:
        return name
    key = getattr(Key, name.lower(), None)
    return key if isinstance(key, Key) else None


def release_all():
    for b in list(held_buttons):
        mouse.release(b)
    held_buttons.clear()
    for k in list(held_keys):
        keyboard.release(k)
    held_keys.clear()


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def handle(msg):
    t = msg.get("t")
    if t == "m":                                   # relative cursor move
        dx = clamp(int(msg.get("x", 0)), -500, 500)
        dy = clamp(int(msg.get("y", 0)), -500, 500)
        if dx or dy:
            mouse.move(dx, dy)
    elif t == "b":                                 # mouse button
        button = BUTTONS.get(msg.get("b"))
        if button is None:
            return
        if msg.get("d"):
            mouse.press(button)
            held_buttons.add(button)
        else:
            mouse.release(button)
            held_buttons.discard(button)
    elif t == "w":                                 # wheel ticks, positive = up
        n = clamp(int(msg.get("n", 0)), -20, 20)
        if n:
            mouse.scroll(0, n)
    elif t == "k":                                 # keyboard key
        key = resolve_key(str(msg.get("k", "")))
        if key is None:
            return
        if msg.get("d"):
            keyboard.press(key)
            held_keys.add(key)
        else:
            keyboard.release(key)
            held_keys.discard(key)
    elif t == "text":                              # typed / dictated text from the phone keyboard
        s = str(msg.get("s", ""))[:500]
        if s:
            keyboard.type(s)
    elif t == "key":                               # tap a key n times (Backspace, Enter...)
        key = resolve_key(str(msg.get("k", "")))
        if key is None:
            return
        for _ in range(clamp(int(msg.get("n", 1)), 1, 50)):
            keyboard.press(key)
            keyboard.release(key)
    elif t == "release":
        release_all()


def lan_ips():
    ips = []
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))           # no packet is actually sent
        ips.append(s.getsockname()[0])
    except OSError:
        pass
    finally:
        s.close()
    try:                                           # also catches USB-tethering adapters
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            if not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except OSError:
        pass
    return ips or ["127.0.0.1"]


def make_app(token):
    def check(request):
        if request.query.get("t") != token:
            raise web.HTTPForbidden()

    async def state_get(request):
        check(request)
        if not STATE_FILE.exists():
            raise web.HTTPNotFound()
        return web.Response(text=STATE_FILE.read_text(encoding="utf-8"),
                            content_type="application/json")

    async def state_post(request):
        check(request)
        body = await request.read()
        if len(body) > 1_000_000:
            raise web.HTTPBadRequest(text="too large")
        try:
            json.loads(body)
        except ValueError:
            raise web.HTTPBadRequest(text="not json")
        tmp = STATE_FILE.with_suffix(".tmp")      # write then swap, so a crash can't corrupt it
        tmp.write_bytes(body)
        tmp.replace(STATE_FILE)
        return web.Response(text="ok")

    async def index(request):
        if request.query.get("t") != token:
            raise web.HTTPForbidden(text="Missing or wrong pairing code. Use the link printed by receiver.py.")
        return web.Response(text=(HERE / "index.html").read_text(encoding="utf-8"),
                            content_type="text/html")

    async def ws_handler(request):
        if request.query.get("t") != token:
            raise web.HTTPForbidden()
        ws = web.WebSocketResponse(heartbeat=15)
        await ws.prepare(request)
        print(f"+ phone connected from {request.remote}")
        try:
            async for m in ws:
                if m.type == WSMsgType.TEXT:
                    try:
                        handle(json.loads(m.data))
                    except (ValueError, TypeError):
                        pass
        finally:
            release_all()                          # never leave a button stuck down
            print(f"- phone disconnected ({request.remote})")
        return ws

    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_get("/ws", ws_handler)
    app.router.add_get("/api/state", state_get)
    app.router.add_post("/api/state", state_post)
    return app


def main():
    ap = argparse.ArgumentParser(description="Touch Cursor receiver")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--token", default=None, help="pairing code (random if omitted)")
    args = ap.parse_args()

    token = args.token or secrets.token_urlsafe(6)
    urls = [f"http://{ip}:{args.port}/?t={token}" for ip in lan_ips()]

    print("\nTouch Cursor is running. Open one of these on your phone:\n")
    for u in urls:
        print("   ", u)
    try:
        import qrcode
        qr = qrcode.QRCode(border=1)
        qr.add_data(urls[0])
        print()
        qr.print_ascii(invert=True)
    except ImportError:
        print("\n(pip install qrcode to show a QR code here)")
    print("\nCtrl+C to stop.\n")

    web.run_app(make_app(token), host="0.0.0.0", port=args.port, print=None)


if __name__ == "__main__":
    main()
