"""Captures du tableau de bord pour le rapport (Edge sans fenetre) : python scripts/captures.py"""
import asyncio
import base64
import json
import pathlib
import subprocess
import tempfile
import urllib.parse
import urllib.request

from tornado.websocket import websocket_connect

SORTIE = pathlib.Path(__file__).resolve().parent.parent / "resultats" / "captures"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PAGES = {"supervision": ("Supervision", 1010), "investigation": ("Investigation", 1260), "pilotage": ("Pilotage RSSI", 960),
         "performances": ("Performances", 880), "audit": ("Audit", 560)}


async def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profil:
        p = subprocess.Popen([EDGE, "--headless=new", "--remote-debugging-port=9333", "--remote-allow-origins=*",
                              f"--user-data-dir={profil}", "--hide-scrollbars", "about:blank"])
        try:
            for _ in range(40):
                await asyncio.sleep(.5)
                try:
                    cible = next(x for x in json.load(urllib.request.urlopen("http://127.0.0.1:9333/json")) if x["type"] == "page")
                    break
                except (OSError, StopIteration):
                    continue
            ws, n = await websocket_connect(cible["webSocketDebuggerUrl"], max_message_size=1 << 28), 0

            async def cdp(m, **a):
                nonlocal n
                n += 1
                await ws.write_message(json.dumps({"id": n, "method": m, "params": a}))
                while True:
                    r = json.loads(await ws.read_message())
                    if r.get("id") == n:
                        return r.get("result", r)
            for nom, (onglet, h) in PAGES.items():
                await cdp("Emulation.setDeviceMetricsOverride", width=1400, height=h, deviceScaleFactor=1.5, mobile=False)
                await cdp("Page.navigate", url="http://localhost:8501/?onglet=" + urllib.parse.quote(onglet))
                await asyncio.sleep(14)
                r = await cdp("Page.captureScreenshot", format="png")
                f = SORTIE / f"{nom}.png"
                f.write_bytes(base64.b64decode(r["data"]))
                print(nom, f.stat().st_size // 1024, "Ko")
            await cdp("Browser.close")
        finally:
            p.terminate()


asyncio.run(main())
