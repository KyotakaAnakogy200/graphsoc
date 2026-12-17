# -*- coding: utf-8 -*-
"""Mise en forme commune des documents GraphSOC (page de garde, sommaire, styles Garamond).
La proposition validee sert de gabarit : on garde la page de garde et le sommaire, on remplace le corps.
Utilise par build_cahier.py et build_rapport.py."""
import html, pathlib, re, shutil, zipfile
from lxml import etree
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOD = ROOT / "modeles"
GABARIT = ROOT / "Proposition de projet GraphSOC LOUA Pépé Marcel.docx"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}
esc = lambda t: html.escape(t, quote=False)
GAR = '<w:rFonts w:ascii="Garamond" w:hAnsi="Garamond" w:cs="Garamond"/>'
MONO = '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas"/>'
FR = '<w:lang w:val="fr-FR"/>'


def run(t, rpr=""):
    return f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{esc(t)}</w:t></w:r>'


def inline(text, size=24, extra=""):
    sz = f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
    out = ""
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`|_[^_]+_)", text):
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            out += run(part[2:-2], GAR + "<w:b/><w:bCs/>" + extra + sz + FR)
        elif part.startswith("`") and part.endswith("`") and len(part) > 2:
            out += run(part[1:-1], MONO + f'<w:noProof/><w:sz w:val="{size-4}"/><w:szCs w:val="{size-4}"/>')
        elif part.startswith("_") and part.endswith("_") and len(part) > 2 and " " not in part[:2]:
            out += run(part[1:-1], GAR + "<w:i/><w:iCs/>" + extra + sz + FR)
        elif part:
            out += run(part, GAR + extra + sz + FR)
    return out


B = []
add = B.append
bm = [500]


def titre1(t):
    bm[0] += 1
    add(f'<w:p><w:pPr><w:pStyle w:val="Titre1"/><w:keepNext/><w:keepLines/><w:spacing w:before="300" w:after="160"/><w:jc w:val="both"/></w:pPr>'
        f'<w:bookmarkStart w:id="{bm[0]}" w:name="_Toc9{bm[0]}"/>'
        f'{run(t, GAR + "<w:b/><w:bCs/><w:color w:val=\"1F3864\"/><w:sz w:val=\"36\"/><w:szCs w:val=\"36\"/>" + FR)}'
        f'<w:bookmarkEnd w:id="{bm[0]}"/></w:p>')


def titre2(t):
    bm[0] += 1
    add(f'<w:p><w:pPr><w:pStyle w:val="Titre2"/><w:keepNext/><w:keepLines/><w:spacing w:before="200" w:after="100"/><w:jc w:val="both"/></w:pPr>'
        f'<w:bookmarkStart w:id="{bm[0]}" w:name="_Toc9{bm[0]}"/>'
        f'{run(t, GAR + "<w:b/><w:bCs/><w:color w:val=\"000000\"/><w:sz w:val=\"30\"/><w:szCs w:val=\"30\"/>" + FR)}'
        f'<w:bookmarkEnd w:id="{bm[0]}"/></w:p>')


def para(t, keep=False):
    add(f'<w:p><w:pPr>{"<w:keepNext/>" if keep else ""}<w:spacing w:after="100"/><w:jc w:val="both"/></w:pPr>{inline(t)}</w:p>')


def puces(items):
    for t in items:
        add(f'<w:p><w:pPr><w:pStyle w:val="Paragraphedeliste"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>'
            f'<w:spacing w:after="40"/><w:jc w:val="both"/></w:pPr>{inline(t)}</w:p>')
    add('<w:p><w:pPr><w:spacing w:after="0" w:line="120" w:lineRule="exact"/></w:pPr></w:p>')


def code(lignes):
    for i, c in enumerate(lignes):
        last = i == len(lignes) - 1
        add(f'<w:p><w:pPr>{"" if last else "<w:keepNext/>"}<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>'
            f'<w:spacing w:after="{120 if last else 0}" w:line="240" w:lineRule="auto"/><w:ind w:left="284"/></w:pPr>'
            f'{run(c, MONO + "<w:noProof/><w:sz w:val=\"19\"/><w:szCs w:val=\"19\"/>")}</w:p>')


num = {"Figure": 0, "Tableau": 0}


def legende(kind, texte, keep=False):
    num[kind] += 1
    rpr = GAR + '<w:color w:val="2F5496"/><w:sz w:val="22"/><w:szCs w:val="22"/>' + FR
    add(f'<w:p><w:pPr><w:pStyle w:val="Lgende"/>{"<w:keepNext/>" if keep else ""}<w:spacing w:before="40" w:after="160"/><w:jc w:val="center"/></w:pPr>'
        f'{run(kind + " ", rpr)}<w:r><w:rPr>{rpr}</w:rPr><w:fldChar w:fldCharType="begin"/></w:r>'
        f'<w:r><w:rPr>{rpr}</w:rPr><w:instrText xml:space="preserve"> SEQ {kind} \\* ARABIC </w:instrText></w:r>'
        f'<w:r><w:rPr>{rpr}</w:rPr><w:fldChar w:fldCharType="separate"/></w:r>{run(str(num[kind]), rpr)}'
        f'<w:r><w:rPr>{rpr}</w:rPr><w:fldChar w:fldCharType="end"/></w:r>{run(" : " + texte, rpr)}</w:p>')


def tableau(titre, lignes, widths, size=21):
    legende("Tableau", titre, keep=True)
    total = 9360
    widths = [round(w * total / sum(widths)) for w in widths]
    rows = ""
    for i, ln in enumerate(lignes):
        cells = ""
        for j, t in enumerate(ln):
            fill = '<w:shd w:val="clear" w:color="auto" w:fill="D9E2F3"/>' if i == 0 else ""
            c = inline(f"**{t}**" if i == 0 else t, size)
            cells += (f'<w:tc><w:tcPr><w:tcW w:w="{widths[j]}" w:type="dxa"/>{fill}<w:vAlign w:val="center"/></w:tcPr>'
                      f'<w:p><w:pPr>{"<w:keepNext/>" if i < len(lignes) - 1 else ""}<w:spacing w:before="30" w:after="30" w:line="240" w:lineRule="auto"/></w:pPr>{c}</w:p></w:tc>')
        rows += f'<w:tr><w:trPr><w:cantSplit/>{"<w:tblHeader/>" if i == 0 else ""}</w:trPr>{cells}</w:tr>'
    grid = "".join(f'<w:gridCol w:w="{x}"/>' for x in widths)
    b = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="8EAADB"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
    add(f'<w:tbl><w:tblPr><w:tblW w:w="{total}" w:type="dxa"/><w:jc w:val="center"/><w:tblBorders>{b}</w:tblBorders>'
        f'<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="85" w:type="dxa"/><w:right w:w="85" w:type="dxa"/></w:tblCellMar></w:tblPr>'
        f'<w:tblGrid>{grid}</w:tblGrid>{rows}</w:tbl>'
        f'<w:p><w:pPr><w:spacing w:after="60"/></w:pPr></w:p>')


medias = []


def figure(base, texte, largeur_cm, png=None):
    """base : nom du modele ; png : autre image (capture, graphique)."""
    png = pathlib.Path(png) if png else MOD / f"{base}_hd.png"
    w, h = Image.open(png).size
    n = len(medias) + 1
    rid = f"rIdDoc{n}"
    medias.append((rid, f"media/doc_{n}.png", png))
    cx = int(largeur_cm * 360000)
    cy = int(cx * h / w)
    a = "http://schemas.openxmlformats.org/drawingml/2006"
    add(f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="40"/><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:noProof/></w:rPr><w:drawing>'
        f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
        f'<wp:docPr id="{900 + n}" name="Figure GS {n}" descr="{html.escape(texte)}"/>'
        f'<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="{a}/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
        f'<a:graphic xmlns:a="{a}/main"><a:graphicData uri="{a}/picture"><pic:pic xmlns:pic="{a}/picture">'
        f'<pic:nvPicPr><pic:cNvPr id="0" name="{base}.png"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        f'</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')
    legende("Figure", texte)


def saut_page():
    add('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')


def produire(nom, titre):
    """Assemble le document dans documents/ ; titre : texte de la page de garde."""
    OUT = ROOT / "documents" / f"{nom}.docx"
    tmp = ROOT / "_gabarit"
    if tmp.exists():
        shutil.rmtree(tmp)
    with zipfile.ZipFile(GABARIT) as z:
        z.extractall(tmp)
    doc = tmp / "word" / "document.xml"
    tree = etree.parse(str(doc))
    root = tree.getroot()
    body = root.find("w:body", NS)
    elems = list(body)
    # 0 : vide, 1 : page de garde (+ fin de section), 2 : sommaire, 3 : fin de section du sommaire, 4..n-2 : corps, n-1 : sectPr final
    for el in elems[4:-1]:
        body.remove(el)

    # page de garde : textes
    T = list(elems[1].iter(f"{{{W}}}t"))
    def set_t(i, txt, sz=None):
        T[i].text = txt
        if sz:
            rpr = T[i].getparent().find("w:rPr", NS)
            for tag in ("sz", "szCs"):
                e = rpr.find(f"w:{tag}", NS)
                if e is not None:
                    e.set(f"{{{W}}}val", str(sz))
    for i, t in enumerate(T):                 # la proposition porte deja les autres mentions
        if t.text == "Proposition de projet":
            set_t(i, titre, 48)

    # corps
    frag = etree.fromstring(
        f'<w:body xmlns:w="{W}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        f'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">{"".join(B)}</w:body>')
    pos = list(body).index(elems[3]) + 1
    for i, el in enumerate(frag):
        body.insert(pos + i, el)
    tree.write(str(doc), xml_declaration=True, encoding="UTF-8", standalone=True)

    # relations : nouvelles figures, embleme a la place du logo TP, nettoyage des images inutilisees
    rels_p = tmp / "word" / "_rels" / "document.xml.rels"
    rels = rels_p.read_text(encoding="utf-8")
    shutil.copy(MOD / "GraphSOC_embleme.png", tmp / "word" / "media" / "gs_embleme.png")
    rels = re.sub(r'(Id="rId9"[^>]*Target=")media/[^"]+"', r'\1media/gs_embleme.png"', rels)
    for rid, target, src in medias:
        shutil.copy(src, tmp / "word" / target)
        rels = rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{target}"/></Relationships>')
    xml = doc.read_text(encoding="utf-8")
    used = set(re.findall(r'r:(?:embed|id|link)="([^"]+)"', xml))
    for m in re.finditer(r'<Relationship Id="([^"]+)" Type="[^"]+/image" Target="([^"]+)"/>', rels):
        if m.group(1) not in used:
            rels = rels.replace(m.group(0), "")
    rels_p.write_text(rels, encoding="utf-8")
    refs = set(re.findall(r'Target="media/([^"]+)"', rels))
    for p in (tmp / "word" / "_rels").glob("*.rels"):
        refs |= set(re.findall(r'Target="media/([^"]+)"', p.read_text(encoding="utf-8")))
    for f in (tmp / "word" / "media").iterdir():
        if f.name not in refs:
            f.unlink()
    # sommaire plus compact : il doit tenir sur une page
    st_p = tmp / "word" / "styles.xml"
    st = st_p.read_text(encoding="utf-8")
    for sid in ("TM1", "TM2"):
        i = st.index(f'w:styleId="{sid}"'); j = st.index("</w:style>", i)
        st = st[:i] + st[i:j].replace('<w:spacing w:after="100"/>', '<w:spacing w:after="40"/>') + st[j:]
    st_p.write_text(st, encoding="utf-8")
    # le type png doit etre declare
    ct = (tmp / "[Content_Types].xml").read_text(encoding="utf-8")
    if 'Extension="png"' not in ct:
        ct = ct.replace("<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1)
        (tmp / "[Content_Types].xml").write_text(ct, encoding="utf-8")

    if OUT.exists():
        OUT.unlink()
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(tmp.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(tmp).as_posix())
    shutil.rmtree(tmp)
    print(OUT, "figures:", num["Figure"], "tableaux:", num["Tableau"])
