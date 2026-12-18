"""Enregistre la demonstration du tableau de bord (Edge sans fenetre) pendant le rejeu de l'infiltration.

Produit video/capture/ : images JPEG horodatees + scenes.json (debut de chaque scene, pour les sous-titres).
Usage : python video/enregistrer.py   (plateforme demarree avec docker compose up -d)
"""
import asyncio
import base64
import json
import pathlib
import shutil
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request

from tornado.websocket import websocket_connect

RACINE = pathlib.Path(__file__).resolve().parent.parent
SORTIE = RACINE / "video" / "capture"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
APP = "http://localhost:8501"


def compose(*args, attendre=True):
    cmd = ["docker", "compose", *args]
    return subprocess.run(cmd, cwd=RACINE, capture_output=True, text=True) if attendre else subprocess.Popen(
        cmd, cwd=RACINE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


async def main():
    shutil.rmtree(SORTIE, ignore_errors=True)
    SORTIE.mkdir(parents=True)
    print("remise a zero de la plateforme")
    compose("stop", "streaming")
    print(compose("run", "--rm", "--no-deps", "-T", "outils", "python3", "-m", "graphsoc.remise_a_zero").stdout.strip()[-80:])
    compose("up", "-d", "--no-deps", "streaming", "tableau")
    for _ in range(90):
        if "en ecoute" in subprocess.run(["docker", "logs", "--since", "120s", "graphsoc-streaming"], capture_output=True, text=True).stdout:
            break
        time.sleep(2)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profil:
        nav = subprocess.Popen([EDGE, "--headless=new", "--remote-debugging-port=9334", "--remote-allow-origins=*",
                                f"--user-data-dir={profil}", "--hide-scrollbars", "about:blank"])
        try:
            await scenario()
        finally:
            nav.terminate()


async def scenario():
    for _ in range(40):
        await asyncio.sleep(.5)
        try:
            cible = next(x for x in json.load(urllib.request.urlopen("http://127.0.0.1:9334/json")) if x["type"] == "page")
            break
        except (OSError, StopIteration):
            continue
    ws = await websocket_connect(cible["webSocketDebuggerUrl"], max_message_size=1 << 28)
    n, images, scenes, t0 = 0, [], [], None

    async def cdp(m, **a):
        nonlocal n
        n += 1
        await ws.write_message(json.dumps({"id": n, "method": m, "params": a}))
        while True:
            r = json.loads(await ws.read_message())
            if r.get("id") == n:
                return r.get("result", r)

    async def js(code):
        return (await cdp("Runtime.evaluate", expression=code, awaitPromise=True)).get("result", {}).get("value")

    async def filmer(duree, action=None):
        """Capture en continu pendant `duree` secondes ; `action` est lancee au debut."""
        fin = time.time() + duree
        if action:
            await action()
        while time.time() < fin:
            r = await cdp("Page.captureScreenshot", format="jpeg", quality=82)
            await asyncio.sleep(0.12)          # environ 5 images/s : la capture ne doit pas ralentir la plateforme
            t = time.time() - t0
            f = SORTIE / f"{len(images):05d}.jpg"
            f.write_bytes(base64.b64decode(r["data"]))
            images.append({"fichier": f.name, "t": round(t, 3)})

    def scene(nom):
        scenes.append({"scene": nom, "t": round(time.time() - t0, 3)})
        print(f"{time.time() - t0:6.1f} s  {nom}", flush=True)

    def onglet(nom):
        async def f():          # actualise toute la page, puis ouvre l'onglet (sans rechargement, donc sans ecran blanc)
            await js("""[...document.querySelectorAll('button')].find(b => b.innerText.includes('Actualiser')).click()""")
            await asyncio.sleep(2.5)
            await js("document.querySelector('[data-testid=stMain]').scrollTo(0, 0)")
            await js(f"""[...document.querySelectorAll('button[role=tab]')].find(b => b.innerText.trim() == '{nom}').click()""")
            await asyncio.sleep(1.2)
        return f

    def defiler(px):
        async def f():
            for _ in range(20):
                await js(f"document.querySelector('[data-testid=stMain]').scrollBy(0, {px / 20})")
                await asyncio.sleep(.05)
        return f

    def bouton(texte):
        return lambda: js(f"""[...document.querySelectorAll('button')].find(b => b.innerText.includes('{texte}')).click()""")

    await cdp("Emulation.setDeviceMetricsOverride", width=1600, height=900, deviceScaleFactor=1.0, mobile=False)
    await cdp("Page.navigate", url=APP)
    await asyncio.sleep(12)
    t0 = time.time()
    scene("accueil")
    await filmer(5)
    scene("rejeu")
    rejeu = compose("run", "--rm", "--no-deps", "-T", "outils", "python3", "-m", "graphsoc.rejoueur",
                    "--jour", "2017-07-06", "--de", "18:00", "--a", "18:45", "--debit", "450", attendre=False)
    # on reste sur la supervision tant que l'attaque de 192.168.10.8 n'est pas bien visible
    from pymongo import MongoClient
    env = dict(l.split("=", 1) for l in (RACINE / ".env").read_text(encoding="utf-8").split() if "=" in l)
    inc = MongoClient("mongodb://127.0.0.1:27018", username=env["MONGO_UTIL"], password=env["MONGO_MDP"])["graphsoc"].incidents
    await filmer(30)
    while (inc.find_one({"_id": "192.168.10.8|2017-07-06"}) or {}).get("nb_flux", 0) < 8000:
        await filmer(2)
    await filmer(6)
    scene("investigation")
    await filmer(16, onglet("Investigation"))
    scene("journal")
    await filmer(8, defiler(700))
    scene("pilotage")
    await filmer(8, onglet("Pilotage RSSI"))
    scene("attck")
    await filmer(7, defiler(650))
    scene("performances")
    await filmer(9, onglet("Performances"))
    scene("fin_rejeu")
    await filmer(4, onglet("Supervision"))
    while rejeu.poll() is None:
        await filmer(2)
    await filmer(8)
    scene("audit")
    await filmer(4, onglet("Audit"))
    await filmer(7, bouton("Sceller"))
    scene("verification")
    await filmer(8, bouton("Vérifier"))
    scene("fin")
    (SORTIE / "scenes.json").write_text(json.dumps({"images": images, "scenes": scenes}, indent=1), encoding="utf-8")
    print(len(images), "images en", round(time.time() - t0), "s")


asyncio.run(main())
