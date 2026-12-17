# -*- coding: utf-8 -*-
"""Embleme de la page de garde GraphSOC : bouclier + graphe de machines, chemin d'attaque en rouge."""
import math, pathlib
from PIL import Image, ImageDraw, ImageFont

OUT = pathlib.Path(__file__).resolve().parent.parent / "modeles" / "GraphSOC_embleme.png"
S = 1200
im = Image.new("RGB", (S, S), "white")
d = ImageDraw.Draw(im)
NAVY, BLUE, RED, GREY = (31, 56, 100), (47, 84, 150), (200, 40, 40), (210, 218, 232)

# bouclier
cx, y0, w, h = S // 2, 60, 760, 860
def bez(p0, p1, p2, n=40):
    return [((1-t)**2*p0[0]+2*(1-t)*t*p1[0]+t*t*p2[0], (1-t)**2*p0[1]+2*(1-t)*t*p1[1]+t*t*p2[1]) for t in (i/n for i in range(n+1))]
L, R, mid = cx - w // 2, cx + w // 2, y0 + int(h * 0.45)
pts = bez((L, y0 + 70), (cx, y0 - 30), (R, y0 + 70)) + [(R, mid)] + bez((R, mid), (R, y0 + int(h * 0.85)), (cx, y0 + h))
pts += bez((cx, y0 + h), (L, y0 + int(h * 0.85)), (L, mid))[1:] + [(L, y0 + 70)]
d.polygon(pts, fill=BLUE)
d.line(pts, fill=NAVY, width=16, joint="curve")
# graphe
N = {"a": (420, 250), "b": (600, 200), "c": (780, 250), "d": (400, 430), "e": (600, 400),
     "f": (800, 430), "g": (500, 600), "h": (700, 600), "i": (600, 760)}
E = [("a", "b"), ("b", "c"), ("a", "d"), ("a", "e"), ("c", "f"), ("d", "e"), ("e", "f"), ("d", "g"),
     ("e", "h"), ("f", "h"), ("g", "i"), ("h", "i"), ("g", "h")]
ATT = [("b", "e"), ("e", "g"), ("g", "i")]
for a, b in E:
    d.line([N[a], N[b]], fill=GREY, width=7)
for a, b in ATT:
    d.line([N[a], N[b]], fill=RED, width=11)
for k, (x, y) in N.items():
    r = 34 if k in "begi" else 28
    col = RED if k in "begi" else "white"
    d.ellipse([x - r, y - r, x + r, y + r], fill=col, outline=NAVY if col == "white" else (140, 20, 20), width=5)

# legende
f1 = ImageFont.truetype("C:/Windows/Fonts/GARABD.TTF", 64)
f2 = ImageFont.truetype("C:/Windows/Fonts/GARA.TTF", 46)
for txt, f, y, col in (("Détection d'intrusions par graphe", f1, 960, NAVY),
                       ("Kafka · Spark · MongoDB · Cassandra · Redis · Neo4j", f2, 1050, (90, 90, 90))):
    tw = d.textlength(txt, font=f)
    d.text(((S - tw) / 2, y), txt, font=f, fill=col)
im.save(OUT, dpi=(300, 300))
print(OUT)
