"""Moteur de l'article : une seule source, deux sorties (Word deux colonnes au format IEEE et LaTeX IEEEtran)."""
import pathlib
import re

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROMAINS = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]


def tex_echappe(t):
    t = t.replace("\\", r"\textbackslash ")
    for a, b in (("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"), ("_", r"\_"), ("→", r"$\rightarrow$"), ("≤", r"$\leq$"),
                 ("≥", r"$\geq$"), ("×", r"$\times$"), ("±", r"$\pm$"), ("–", "--"), ("“", "``"), ("”", "''"), ("’", "'"), ("<", r"$<$"), (">", r"$>$"), ("−", "$-$")):
        t = t.replace(a, b)
    return t


class Article:
    def __init__(self, titre, auteur, lignes_auteur):
        self.titre, self.auteur, self.lignes = titre, auteur, lignes_auteur
        self.n1 = self.n2 = self.nt = self.nf = 0
        self.tex, d = [], Document()
        self.d = d
        s = d.sections[0]
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.left_margin = s.right_margin = Cm(1.65)
        s.top_margin, s.bottom_margin = Cm(1.9), Cm(2.5)
        st = d.styles["Normal"]
        st.font.name, st.font.size = "Times New Roman", Pt(10)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        st.element.rPr.append(self._el("w:lang", val="en-US"))
        st.paragraph_format.space_after = st.paragraph_format.space_before = Pt(0)
        p = self._p(titre, 23, AL.CENTER, apres=10)
        p.style = d.styles["Normal"]
        self._p(auteur, 11, AL.CENTER)
        for l in lignes_auteur:
            self._p(l, 10, AL.CENTER, italique=True)
        self._p("", 8)
        s2 = d.add_section(WD_SECTION.CONTINUOUS)
        c = s2._sectPr.find(qn("w:cols"))
        c.set(qn("w:num"), "2")
        c.set(qn("w:space"), "360")

    def _el(self, nom, **a):
        e = OxmlElement(nom)
        for k, v in a.items():
            e.set(qn(f"w:{k}"), v)
        return e

    def _runs(self, p, t, taille, gras=False, italique=False):
        for m in re.split(r"(\*\*.+?\*\*|_[^_]+_(?!\w))", t):
            if not m:
                continue
            g, i = m.startswith("**"), m.startswith("_") and m.endswith("_") and len(m) > 2
            r = p.add_run(m[2:-2] if g else m[1:-1] if i else m)
            r.font.size, r.bold, r.italic = Pt(taille), gras or g, italique or i
        return p

    def _p(self, t, taille=10, al=AL.JUSTIFY, gras=False, italique=False, apres=0, avant=0, retrait=0, suite=False):
        p = self.d.add_paragraph()
        f = p.paragraph_format
        f.alignment, f.space_after, f.space_before, f.first_line_indent, f.keep_with_next = al, Pt(apres), Pt(avant), Cm(retrait), suite
        return self._runs(p, t, taille, gras, italique)

    def _t(self, t):          # texte -> LaTeX
        out = ""
        for m in re.split(r"(\*\*.+?\*\*|_[^_]+_(?!\w)|\[\d+(?:\], \[\d+)*\])", t):
            if m.startswith("**"):
                out += r"\textbf{" + tex_echappe(m[2:-2]) + "}"
            elif re.fullmatch(r"_[^_]+_", m):
                out += r"\emph{" + tex_echappe(m[1:-1]) + "}"
            elif re.fullmatch(r"\[\d+(?:\], \[\d+)*\]", m):
                out += r"\cite{" + ",".join("r" + x for x in re.findall(r"\d+", m)) + "}"
            else:
                out += tex_echappe(m)
        return out

    def resume(self, t, mots):
        self._runs(self._p("", 9, apres=4), t, 9, gras=True)
        self.d.paragraphs[-1].runs[0].text = "Abstract—" + self.d.paragraphs[-1].runs[0].text
        self._runs(self._p("", 9, apres=6), "Keywords—" + mots, 9, gras=True, italique=True)
        self.tex.append("\\begin{abstract}\n" + self._t(t) + "\n\\end{abstract}\n\\begin{IEEEkeywords}\n" + self._t(mots) + "\n\\end{IEEEkeywords}")

    def sec(self, t, numero=True):
        self.n2 = 0
        if numero:
            self.n1 += 1
        p = self._p((f"{ROMAINS[self.n1]}. " if numero else "") + t, 10, AL.CENTER, avant=8, apres=4, suite=True)
        for r in p.runs:
            r.font.small_caps = True
        p._p.get_or_add_pPr().append(self._el("w:outlineLvl", val="0"))
        self.tex.append(f"\\section{'' if numero else '*'}{{{self._t(t)}}}")

    def sub(self, t):
        self.n2 += 1
        self._p(f"{chr(64 + self.n2)}. {t}", 10, AL.LEFT, italique=True, avant=5, apres=3, suite=True)
        self.tex.append(f"\\subsection{{{self._t(t)}}}")

    def p(self, t):
        self._p(t, retrait=.36)
        self.tex.append(self._t(t) + "\n")

    def puces(self, items):
        for t in items:
            p = self._p("•\t" + t, 10)
            p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Cm(.63), Cm(-.4)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(.63))
        self.tex.append("\\begin{itemize}\n" + "\n".join("\\item " + self._t(t) for t in items) + "\n\\end{itemize}")

    def figure(self, chemin, legende, largeur=3.4):
        self.nf += 1
        p = self._p("", 8, AL.CENTER, avant=6, suite=True)
        p.add_run().add_picture(str(chemin), width=Inches(largeur))
        self._p(f"Fig. {self.nf}. {legende}", 8, AL.JUSTIFY, avant=3, apres=8)
        n = pathlib.Path(chemin).name
        self.tex.append(f"\\begin{{figure}}[!t]\n\\centering\n\\includegraphics[width=\\columnwidth]{{figures/{n}}}\n\\caption{{{self._t(legende)}}}\n\\end{{figure}}")

    def tableau(self, titre, lignes, largeurs, gras=()):
        self.nt += 1
        num = ROMAINS[self.nt]
        self._p(f"TABLE {num}", 8, AL.CENTER, avant=8, suite=True)
        p = self._p(titre, 8, AL.CENTER, apres=3, suite=True)
        for r in p.runs:
            r.font.small_caps = True
        t = self.d.add_table(len(lignes), len(lignes[0]))
        t.alignment = 1
        t.autofit = False
        tot = 8.6 / sum(largeurs)
        for i, l in enumerate(lignes):
            for j, v in enumerate(l):
                c = t.cell(i, j)
                c.width = Cm(largeurs[j] * tot)
                q = c.paragraphs[0]
                q.alignment = AL.LEFT if j == 0 else AL.CENTER
                q.paragraph_format.keep_with_next = i < len(lignes) - 1
                self._runs(q, str(v), 8, gras=i == 0 or (i, j) in gras)
                pr = c._tc.get_or_add_tcPr()
                b = self._el("w:tcBorders")
                for cote, cond in (("top", i == 0), ("bottom", i in (0, len(lignes) - 1))):
                    if cond:
                        b.append(self._el(f"w:{cote}", val="single", sz="6", space="0", color="000000"))
                pr.append(b)
                m = self._el("w:tcMar")
                for cote in ("left", "right"):
                    m.append(self._el(f"w:{cote}", w="40", type="dxa"))
                pr.append(m)
            t.rows[i]._tr.get_or_add_trPr().append(self._el("w:cantSplit"))
        self._p("", 5, apres=3)
        corps = " \\\\\n".join(" & ".join((r"\textbf{" + self._t(str(v)) + "}") if i == 0 or (i, j) in gras else self._t(str(v)) for j, v in enumerate(l))
                               + (" \\\\\n\\midrule" if i == 0 else "") for i, l in enumerate(lignes)).replace("\\midrule \\\\", "\\midrule")
        self.tex.append("\\begin{table}[!t]\n\\caption{" + self._t(titre) + "}\n\\centering\n\\resizebox{\\columnwidth}{!}{%\n\\begin{tabular}{l" + "c" * (len(lignes[0]) - 1)
                        + "}\n\\toprule\n" + corps + " \\\\\n\\bottomrule\n\\end{tabular}}\n\\end{table}")

    def references(self, refs):
        self.sec("References", numero=False)
        self.tex.pop()
        for i, r in enumerate(refs, 1):
            p = self._p(f"[{i}]\t{r}", 8)
            p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Cm(.6), Cm(-.6)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(.6))
        self.tex.append("\\begin{thebibliography}{99}\n" + "\n".join(f"\\bibitem{{r{i}}} {self._t(r)}" for i, r in enumerate(refs, 1)) + "\n\\end{thebibliography}")

    def enregistrer(self, docx, tex):
        self.d.core_properties.title, self.d.core_properties.author = self.titre, self.auteur
        self.d.save(docx)
        aut = " \\\\\n".join(f"\\textit{{{self._t(l)}}}" for l in self.lignes)
        pathlib.Path(tex).write_text(
            "\\documentclass[conference]{IEEEtran}\n\\usepackage[utf8]{inputenc}\n\\usepackage[T1]{fontenc}\n\\usepackage{graphicx,booktabs,cite}\n\\begin{document}\n"
            f"\\title{{{self._t(self.titre)}}}\n\\author{{\\IEEEauthorblockN{{{self.auteur}}}\n\\IEEEauthorblockA{{{aut}}}}}\n\\maketitle\n\n"
            + "\n\n".join(self.tex) + "\n\\end{document}\n", encoding="utf-8", newline="\n")
