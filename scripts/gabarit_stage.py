"""Mise en forme du rapport de stage CMC-CS (page de garde, en-tetes par chapitre, pages de chapitre, Garamond),
appliquee au rapport GraphSOC. Le .docx d'origine sert de gabarit et n'est jamais modifie."""
import copy
import html
import pathlib
import re
import shutil
import zipfile

from lxml import etree
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
GABARIT = pathlib.Path.home() / "OneDrive/Documents/Rapport Stage CMC CS LOUA Pépé Marcel.docx"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_ = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS = {"w": W}
NSDECL = (f'xmlns:w="{W}" xmlns:r="{R_}" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
          'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')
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
            out += run(part[1:-1], MONO + f'<w:noProof/><w:sz w:val="{size - 4}"/><w:szCs w:val="{size - 4}"/>')
        elif part.startswith("_") and part.endswith("_") and len(part) > 2 and " " not in part[:2]:
            out += run(part[1:-1], GAR + "<w:i/><w:iCs/>" + extra + sz + FR)
        elif part:
            out += run(part, GAR + extra + sz + FR)
    return out


class Rapport:
    """Accumule le corps du document ; chaque element est une chaine XML ou un element lxml du gabarit."""

    def __init__(self):
        self.tmp = ROOT / "_gabarit_stage"
        if self.tmp.exists():
            shutil.rmtree(self.tmp)
        with zipfile.ZipFile(GABARIT) as z:
            z.extractall(self.tmp)
        self.doc = self.tmp / "word/document.xml"
        self.tree = etree.parse(str(self.doc))
        self.body = self.tree.getroot().find("w:body", NS)
        self.g = list(self.body)                      # elements du gabarit, par indice
        self.B, self.medias, self.entetes, self.pieds = [], [], [], []
        self.num = {"Figure": 0, "Tableau": 0}
        self.rels = (self.tmp / "word/_rels/document.xml.rels").read_text(encoding="utf-8")

    # ---------------------------------------------------------------- briques
    def add(self, x):
        self.B.append(x)

    def gab(self, i, remplacements=None):
        """Copie de l'element i du gabarit, textes remplaces, signets retires (le sommaire les recree)."""
        e = copy.deepcopy(self.g[i])
        for x in e.iter():                            # identifiants de paragraphe : uniques dans le document
            for k in [k for k in x.attrib if k.endswith("}paraId") or k.endswith("}textId")]:
                del x.attrib[k]
        for tag in ("bookmarkStart", "bookmarkEnd"):
            for b in e.iter(f"{{{W}}}{tag}"):
                b.getparent().remove(b)
        if remplacements:
            ts = list(e.iter(f"{{{W}}}t"))
            for ancien, nouveau in remplacements.items():
                for t in ts:
                    if t.text and ancien in t.text:
                        t.text = t.text.replace(ancien, nouveau)
        self.add(e)
        return e

    def titre_centre(self, t, taille=56):
        """Titre de page liminaire (Resume, Abstract...) : Titre1 centre, gras italique, bleu du gabarit."""
        rpr = GAR + f'<w:b/><w:bCs/><w:i/><w:iCs/><w:sz w:val="{taille}"/><w:szCs w:val="{taille}"/>' + FR
        self.add(f'<w:p><w:pPr><w:pStyle w:val="Titre1"/><w:spacing w:after="240"/><w:jc w:val="center"/><w:rPr>{rpr}</w:rPr></w:pPr>{run(t, rpr)}</w:p>')

    def h1(self, t):
        rpr = GAR + '<w:color w:val="000000" w:themeColor="text1"/><w:sz w:val="36"/><w:szCs w:val="36"/>' + FR
        self.add(f'<w:p><w:pPr><w:pStyle w:val="Titre1"/><w:keepNext/><w:spacing w:before="320" w:after="120"/><w:rPr>{rpr}</w:rPr></w:pPr>{run(t, rpr)}</w:p>')

    def h2(self, t):
        rpr = GAR + '<w:color w:val="000000" w:themeColor="text1"/><w:sz w:val="32"/><w:szCs w:val="32"/>' + FR
        self.add(f'<w:p><w:pPr><w:pStyle w:val="Titre2"/><w:keepNext/><w:spacing w:before="200" w:after="80"/><w:ind w:left="284"/><w:rPr>{rpr}</w:rPr></w:pPr>{run(t, rpr)}</w:p>')

    def para(self, t, keep=False, retrait=True):
        self.add(f'<w:p><w:pPr>{"<w:keepNext/>" if keep else ""}<w:spacing w:after="120" w:line="276" w:lineRule="auto"/>'
                 f'{"<w:ind w:firstLine=\"720\"/>" if retrait else ""}<w:jc w:val="both"/></w:pPr>{inline(t)}</w:p>')

    def citation(self, t, auteur):
        rpr = '<w:rFonts w:ascii="Script MT Bold" w:hAnsi="Script MT Bold"/><w:sz w:val="22"/><w:szCs w:val="22"/>' + FR
        for x in (t, auteur):
            self.add(f'<w:p><w:pPr><w:spacing w:after="60" w:line="240" w:lineRule="auto"/><w:jc w:val="right"/></w:pPr>{run(x, rpr)}</w:p>')
        self.add('<w:p/>')

    def puces(self, items):
        for t in items:
            self.add(f'<w:p><w:pPr><w:pStyle w:val="Paragraphedeliste"/><w:numPr><w:ilvl w:val="0"/><w:numId w:val="2"/></w:numPr>'
                     f'<w:spacing w:after="60" w:line="276" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr>{inline(t)}</w:p>')
        self.add('<w:p><w:pPr><w:spacing w:after="0" w:line="120" w:lineRule="exact"/></w:pPr></w:p>')

    def code(self, lignes):
        for i, c in enumerate(lignes):
            der = i == len(lignes) - 1
            self.add(f'<w:p><w:pPr>{"" if der else "<w:keepNext/>"}<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>'
                     f'<w:spacing w:after="{140 if der else 0}" w:line="240" w:lineRule="auto"/><w:ind w:left="284"/></w:pPr>'
                     f'{run(c, MONO + "<w:noProof/><w:sz w:val=\"17\"/><w:szCs w:val=\"17\"/>")}</w:p>')

    def legende(self, genre, texte, keep=False):
        self.num[genre] += 1
        rpr = GAR + '<w:b/><w:bCs/><w:i w:val="0"/><w:color w:val="2F5496"/><w:sz w:val="22"/><w:szCs w:val="22"/>' + FR
        self.add(f'<w:p><w:pPr><w:pStyle w:val="Lgende"/>{"<w:keepNext/>" if keep else ""}<w:spacing w:before="60" w:after="200"/><w:jc w:val="center"/></w:pPr>'
                 f'{run(genre + " ", rpr)}<w:r><w:rPr>{rpr}</w:rPr><w:fldChar w:fldCharType="begin"/></w:r>'
                 f'<w:r><w:rPr>{rpr}</w:rPr><w:instrText xml:space="preserve"> SEQ {genre} \\* ARABIC </w:instrText></w:r>'
                 f'<w:r><w:rPr>{rpr}</w:rPr><w:fldChar w:fldCharType="separate"/></w:r>{run(str(self.num[genre]), rpr)}'
                 f'<w:r><w:rPr>{rpr}</w:rPr><w:fldChar w:fldCharType="end"/></w:r>{run(" : " + texte, rpr)}</w:p>')

    def tableau(self, titre, lignes, largeurs, size=21):
        self.legende("Tableau", titre, keep=True)
        total = 9360
        largeurs = [round(x * total / sum(largeurs)) for x in largeurs]
        rows = ""
        for i, ln in enumerate(lignes):
            cells = ""
            for j, t in enumerate(ln):
                fill = '<w:shd w:val="clear" w:color="auto" w:fill="D9E2F3"/>' if i == 0 else ""
                cells += (f'<w:tc><w:tcPr><w:tcW w:w="{largeurs[j]}" w:type="dxa"/>{fill}<w:vAlign w:val="center"/></w:tcPr>'
                          f'<w:p><w:pPr>{"<w:keepNext/>" if i < len(lignes) - 1 else ""}<w:spacing w:before="30" w:after="30" w:line="240" w:lineRule="auto"/></w:pPr>'
                          f'{inline(f"**{t}**" if i == 0 else t, size)}</w:p></w:tc>')
            rows += f'<w:tr><w:trPr><w:cantSplit/>{"<w:tblHeader/>" if i == 0 else ""}</w:trPr>{cells}</w:tr>'
        grid = "".join(f'<w:gridCol w:w="{x}"/>' for x in largeurs)
        self.add(f'<w:tbl><w:tblPr><w:tblStyle w:val="Grilledutableau"/><w:tblW w:w="{total}" w:type="dxa"/><w:jc w:val="center"/>'
                 f'<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="85" w:type="dxa"/><w:right w:w="85" w:type="dxa"/></w:tblCellMar>'
                 f'<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/></w:tblPr>'
                 f'<w:tblGrid>{grid}</w:tblGrid>{rows}</w:tbl><w:p><w:pPr><w:spacing w:after="80"/></w:pPr></w:p>')

    def figure(self, png, texte, largeur_cm):
        png = pathlib.Path(png)
        w, h = Image.open(png).size
        n = len(self.medias) + 1
        rid = f"rIdGS{n}"
        self.medias.append((rid, f"media/gs_{n}{png.suffix}", png))
        cx = int(largeur_cm * 360000)
        cy = int(cx * h / w)
        self.add(f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="40"/><w:jc w:val="center"/></w:pPr><w:r><w:rPr><w:noProof/></w:rPr><w:drawing>'
                 f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
                 f'<wp:docPr id="{3000 + n}" name="Figure GS {n}" descr="{html.escape(texte)}"/>'
                 f'<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
                 f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>'
                 f'<pic:nvPicPr><pic:cNvPr id="0" name="gs_{n}"/><pic:cNvPicPr/></pic:nvPicPr>'
                 f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                 f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
                 f'</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')
        self.legende("Figure", texte)

    def saut_page(self):
        self.add('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    # -------------------------------------------------------------- sections
    def entete(self, nom):
        """Nouvel en-tete (nom du chapitre + numero de page), copie de celui du chapitre I du gabarit."""
        k = len(self.entetes) + 1
        x = (self.tmp / "word/header7.xml").read_text(encoding="utf-8").replace("Contexte général", esc(nom))
        # identifiants de dessins uniques d'un en-tete a l'autre
        compteur = iter(range(9000 + 20 * k, 9020 + 20 * k))
        x = re.sub(r'(<wp:docPr id=")\d+', lambda m: m.group(1) + str(next(compteur)), x)
        x = re.sub(r'(<v:\w+ id=")[^"]+', lambda m: m.group(1) + f"gs{k}_{next(compteur)}", x)
        (self.tmp / f"word/headerGS{k}.xml").write_text(x, encoding="utf-8")
        rid = f"rIdHGS{k}"
        self.entetes.append((rid, f"headerGS{k}.xml"))
        return rid

    def pied(self):
        """Pied de page numerote, copie de celui du chapitre I avec des identifiants de dessins uniques."""
        k = len(self.pieds) + 1
        x = (self.tmp / "word/footer4.xml").read_text(encoding="utf-8")
        compteur = iter(range(9500 + 20 * k, 9520 + 20 * k))
        x = re.sub(r'(<wp:docPr id=")\d+', lambda m: m.group(1) + str(next(compteur)), x)
        x = re.sub(r'(<v:\w+ id=")[^"]+', lambda m: m.group(1) + f"pied{k}_{next(compteur)}", x)
        x = re.sub(r'wp14:anchorId="[0-9A-F]+"', lambda m: f'wp14:anchorId="{0x5A000000 + 16 * k + next(compteur) % 16:08X}"', x)
        (self.tmp / f"word/footerGS{k}.xml").write_text(x, encoding="utf-8")
        rid = f"rIdFGS{k}"
        self.pieds.append((rid, f"footerGS{k}.xml"))
        return rid

    def fin_section(self, i_gabarit, entete=None):
        """Termine la section avec le sectPr de l'element i du gabarit (en-tete eventuellement remplace)."""
        p = copy.deepcopy(self.g[i_gabarit])
        for x in p.iter():
            for k in [k for k in x.attrib if k.endswith("}paraId") or k.endswith("}textId")]:
                del x.attrib[k]
        sp = p.find(".//w:sectPr", NS) if p.tag != f"{{{W}}}sectPr" else p
        if entete:
            for h in sp.findall("w:headerReference", NS):
                h.set(f"{{{R_}}}id", entete)
            for h in sp.findall("w:footerReference", NS):
                h.set(f"{{{R_}}}id", self.pied())
        self.add(p)

    def chapitre(self, numero, nom):
        """Page de titre du chapitre (copie du gabarit), puis ouverture de la section de contenu."""
        self.gab(130)
        self.gab(131, {"Chapitre I": f"Chapitre {numero}"})
        for i in range(132, 138):
            self.gab(i)
        self.gab(138, {"Contexte général": nom})
        for i in range(139, 148):
            self.gab(i)
        self.fin_section(148)

    # ------------------------------------------------------------- assemblage
    def produire(self, nom, couverture, image_garde):
        frag = etree.fromstring(f"<w:body {NSDECL}>" + "".join(x if isinstance(x, str) else etree.tostring(x, encoding="unicode") for x in self.B) + "</w:body>")
        for e in list(self.body):
            self.body.remove(e)
        for i in range(0, 27):                       # page de garde, sommaire
            self.body.append(self.g[i])
        for e in frag:
            self.body.append(e)
        self.body.append(self.g[-1])                 # sectPr final (en-tete Bibliographie)
        # page de garde : textes
        for e in self.g[0:24]:
            for t in e.iter(f"{{{W}}}t"):
                if t.text:
                    for a, b in couverture.items():
                        if a in t.text:
                            t.text = t.text.replace(a, b)
        # le titre de la page de garde est plus long que l'original : police un peu plus petite
        for t in self.g[0].iter(f"{{{W}}}t"):
            if t.text and t.text.strip() == couverture.get("Rapport de Stage"):
                rpr = t.getparent().find("w:rPr", NS)
                for tag in ("sz", "szCs"):
                    e = rpr.find(f"w:{tag}", NS) if rpr is not None else None
                    if e is not None:
                        e.set(f"{{{W}}}val", str(min(68, 1000 // len(t.text.strip()))))   # le titre tient sur une ligne
        # identifiants de dessins uniques (les pages de chapitre sont copiees)
        for k, d in enumerate(self.tree.getroot().iter("{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}docPr")):
            d.set("id", str(5000 + k))
        self.tree.write(str(self.doc), xml_declaration=True, encoding="UTF-8", standalone=True)

        rels = self.rels
        for rid, cible, src in self.medias:
            shutil.copy(src, self.tmp / "word" / cible)
            rels = rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{cible}"/></Relationships>')
        for genre, liste in (("header", self.entetes), ("footer", self.pieds)):
            for rid, cible in liste:
                rels = rels.replace("</Relationships>", f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/{genre}" Target="{cible}"/></Relationships>')
        # image de la page de garde
        shutil.copy(image_garde, self.tmp / "word/media/image1.jpg")
        (self.tmp / "word/_rels/document.xml.rels").write_text(rels, encoding="utf-8")
        ct = (self.tmp / "[Content_Types].xml").read_text(encoding="utf-8")
        for genre, liste in (("header", self.entetes), ("footer", self.pieds)):
            for _, cible in liste:
                ct = ct.replace("</Types>", f'<Override PartName="/word/{cible}" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.{genre}+xml"/></Types>')
        if 'Extension="png"' not in ct:
            ct = ct.replace("<Default ", '<Default Extension="png" ContentType="image/png"/><Default ', 1)
        (self.tmp / "[Content_Types].xml").write_text(ct, encoding="utf-8")
        # en-tete de la page de garde : logo ISGA a la place de HESTIM, embleme GraphSOC, sans logos de l'entreprise de stage
        isga = Image.open(ROOT / "_logo_isga.png")
        isga.save(self.tmp / "word/media/image4.png")
        shutil.copy(ROOT / "modeles/GraphSOC_embleme.png", self.tmp / "word/media/image3.png")
        h1 = etree.parse(str(self.tmp / "word/header1.xml"))
        for blip in list(h1.getroot().iter("{http://schemas.openxmlformats.org/drawingml/2006/main}blip")):
            if blip.get(f"{{{R_}}}embed") == "rId1":
                r = blip
                while r.tag != f"{{{W}}}r":
                    r = r.getparent()
                r.getparent().remove(r)
        h1.write(str(self.tmp / "word/header1.xml"), xml_declaration=True, encoding="UTF-8", standalone=True)
        # images et parties devenues inutiles
        xml = self.doc.read_text(encoding="utf-8")
        used = set(re.findall(r'r:(?:embed|id|link|dm|lo|qs|cs)="([^"]+)"', xml))
        for m in re.finditer(r'<Relationship Id="([^"]+)" Type="[^"]+/image" Target="([^"]+)"/>', rels):
            if m.group(1) not in used:
                rels = rels.replace(m.group(0), "")
        (self.tmp / "word/_rels/document.xml.rels").write_text(rels, encoding="utf-8")
        refs = set()
        for p in (self.tmp / "word/_rels").glob("*.rels"):
            refs |= set(re.findall(r'Target="media/([^"]+)"', p.read_text(encoding="utf-8")))
        for f in (self.tmp / "word/media").iterdir():
            if f.name not in refs:
                f.unlink()
        out = ROOT / "documents" / f"{nom}.docx"
        if out.exists():
            out.unlink()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(self.tmp.rglob("*")):
                if f.is_file():
                    z.write(f, f.relative_to(self.tmp).as_posix())
        shutil.rmtree(self.tmp)
        (ROOT / "_logo_isga.png").unlink(missing_ok=True)
        print(out, "figures:", self.num["Figure"], "tableaux:", self.num["Tableau"])
