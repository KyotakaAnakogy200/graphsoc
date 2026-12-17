"""Convertit les .emf des modeles en PNG haute definition recadres : python rendu_hd.py nom [nom...]"""
import pathlib, sys
from PIL import Image, ImageChops
MOD = pathlib.Path(__file__).resolve().parent.parent / "modeles"
for n in sys.argv[1:]:
    im = Image.open(MOD / f"{n}.emf")
    im.load(dpi=220)
    im = im.convert("RGB")
    b = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
    im = im.crop((max(0, b[0] - 8), max(0, b[1] - 8), min(im.width, b[2] + 8), min(im.height, b[3] + 8)))
    im.save(MOD / f"{n}_hd.png")
    print(n, im.size)
