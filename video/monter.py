"""Montage de la video sous-titree (dans l'image graphsoc/video, qui contient ffmpeg) :
docker run --rm -v <projet>:/projet -w /projet graphsoc/video:1.0 python3 video/monter.py"""
import json
import pathlib
import subprocess

R = pathlib.Path(__file__).resolve().parent.parent
CAP, CARTES, TRAV = R / "video/capture", R / "video/travail/cartes", R / "video/travail"
SORTIE = R / "documents" / "Vidéo de démonstration GraphSOC LOUA Pépé Marcel.mp4"
FPS = 25
CAPTURE = json.loads((CAP / "scenes.json").read_text(encoding="utf-8"))
SC = {x["scene"]: x["t"] for x in CAPTURE["scenes"]}
IMG = CAPTURE["images"]

# (type, source, duree ou bornes, vitesse, sous-titres [(debut relatif, fin relative, texte)])
SEGMENTS = [
    ("carte", "01_titre", 6, [(0.5, 5.8, "GraphSOC : détecter les intrusions grâce au graphe des communications")]),
    ("carte", "02_probleme", 10, [(0.3, 5, "Un IDS classique analyse chaque connexion séparément."),
                                  (5, 9.8, "Or un attaquant qui se déplace de machine en machine change la structure du réseau.")]),
    ("carte", "03_architecture", 13, [(0.3, 6.5, "Architecture : Kafka, HDFS et Spark, puis quatre bases NoSQL, chacune pour un besoin."),
                                      (6.5, 12.8, "Tout démarre avec une seule commande : docker compose up.")]),
    ("carte", "04_donnees", 10, [(0.3, 5, "Données réelles : 2,1 millions de flux de CIC-IDS2017, version corrigée."),
                                 (5, 9.8, "Démarche ELT : les données brutes restent intactes dans HDFS, Spark les nettoie et les enrichit.")]),
    ("carte", "05_demo", 8, [(0.3, 7.8, "Démonstration : on rejoue l'infiltration du 6 juillet 2017.")]),
    ("direct", ("accueil", "investigation"), 1, [
        (0.3, 6, "Le tableau de bord est vide : le rejoueur va envoyer le trafic dans Kafka."),
        (6, 16, "Spark Structured Streaming analyse chaque micro-lot : liste noire Redis, règles, modèle."),
        (16, 27, "Les flux apparaissent minute par minute ; en orange, le trafic jugé suspect."),
        (27, 38, "Chaque alerte est rattachée à une technique MITRE ATT&CK et à une gravité."),
        (-24, -12, "La machine 192.168.10.8 balaie le réseau : les alertes « découverte interne » s'accumulent."),
        (-12, -0.3, "Le délai entre un flux et son alerte reste de l'ordre de quelques secondes.")]),
    ("direct", ("investigation", "journal"), 1, [
        (0.5, 8, "Investigation : le graphe Neo4j montre les machines touchées par la source."),
        (8, 16, "À droite, les variables qui ont le plus pesé dans la décision (valeurs SHAP).")]),
    ("direct", ("journal", "pilotage"), 1, [(0.3, 8, "Le journal Cassandra donne tous les flux de cette machine sur la période choisie.")]),
    ("direct", ("pilotage", "attck"), 1, [(0.3, 8, "Pilotage RSSI : taux de fausses alertes et fiabilité de chaque couche de détection.")]),
    ("direct", ("attck", "performances"), 1, [(0.3, 7, "Couverture MITRE ATT&CK : quelles techniques sont observées, et à quelle heure.")]),
    ("direct", ("performances", "fin_rejeu"), 1, [(0.3, 9, "Performances : délai et vitesse de traitement de chaque micro-lot, en direct.")]),
    ("direct", ("fin_rejeu", "audit"), 8, [(0.3, 6, "La suite du rejeu, accélérée 8 fois."),
                                          (6, 13, "La machine 192.168.10.8 balaie tout le réseau interne : alertes de découverte interne."),
                                          (13, 40, "Aucun flux n'est perdu : chaque flux émis est enregistré dans Cassandra.")]),
    ("direct", ("audit", "fin"), 1, [(0.3, 9, "Audit : les alertes sont scellées dans un registre chaîné (SHA-256, arbre de Merkle)."),
                                    (9, 19, "La vérification confirme qu'aucune alerte n'a été modifiée après coup.")]),
    ("carte", "06_qr1a", 10, [(0.3, 9.8, "Sur les attaques connues, le graphe améliore nettement la forêt aléatoire.")]),
    ("carte", "07_qr1b", 10, [(0.3, 5, "Sur les attaques jamais vues, le résultat est contrasté :"),
                              (5, 9.8, "énorme gain sur la force brute, perte sur la découverte interne.")]),
    ("carte", "08_controle", 12, [(0.3, 6, "Explication : une seule adresse lance presque toutes les attaques du jeu de données."),
                                  (6, 11.8, "Le graphe apprend alors la place de l'attaquant, pas son comportement.")]),
    ("carte", "09_qr1d", 9, [(0.3, 8.8, "Sans étiquette, en revanche, le graphe est le meilleur signal d'anomalie.")]),
    ("carte", "10_qr2", 10, [(0.3, 9.8, "Sur un ordinateur portable : alerte en moins d'une seconde à 1 000 flux/s, 2 250 flux/s au maximum.")]),
    ("carte", "11_qr3", 10, [(0.3, 9.8, "Neo4j trouve un chemin d'attaque 400 fois plus vite que MongoDB ; Redis est 3 fois plus rapide.")]),
    ("carte", "12_conclusion", 11, [(0.3, 10.8, "Une plateforme complète, et un résultat scientifique honnête sur l'apport du graphe.")]),
    ("carte", "13_fin", 5, []),
]


def ass_temps(t):
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def segment_direct(i, debut, fin, vitesse):
    """Images capturees -> video a 25 im/s ; chaque image de sortie reprend la derniere capture disponible."""
    duree = (fin - debut) / vitesse
    liste, k = [], 0
    for n in range(int(duree * FPS)):
        t = debut + n / FPS * vitesse
        while k + 1 < len(IMG) and IMG[k + 1]["t"] <= t:
            k += 1
        liste.append(IMG[k]["fichier"])
    # concat : une entree par changement d'image
    lignes, prec, nb = [], None, 0
    for f in liste + [None]:
        if f != prec and prec is not None:
            lignes += [f"file '{CAP / prec}'", f"duration {nb / FPS:.4f}"]
            nb = 0
        prec, nb = f, nb + 1
    lst = TRAV / f"seg{i:02d}.txt"
    lst.write_text("\n".join(lignes + [f"file '{CAP / liste[-1]}'"]) + "\n", encoding="utf-8")
    sortie = TRAV / f"seg{i:02d}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-vf", f"scale=1920:1080:flags=lanczos,fps={FPS},format=yuv420p", "-c:v", "libx264", "-preset", "medium",
                    "-crf", "20", "-t", f"{duree:.3f}", str(sortie)], check=True)
    return sortie, duree


def segment_carte(i, nom, duree):
    sortie = TRAV / f"seg{i:02d}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", str(FPS), "-i", str(CARTES / f"{nom}.png"),
                    "-vf", f"fade=in:0:{FPS // 2},fade=out:{int((duree - .5) * FPS)}:{FPS // 2},format=yuv420p", "-t", str(duree),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-tune", "stillimage", str(sortie)], check=True)
    return sortie, duree


def main():
    TRAV.mkdir(exist_ok=True)
    fichiers, sous_titres, t = [], [], 0.0
    for i, (genre, src, param, st) in enumerate(SEGMENTS):
        if genre == "carte":
            f, d = segment_carte(i, src, param)
        else:
            f, d = segment_direct(i, SC[src[0]], SC[src[1]], param)
        fichiers.append(f)
        # un temps negatif se compte depuis la fin du segment
        st = [(a + d if a < 0 else a, b + d if b < 0 else b, x) for a, b, x in st]
        sous_titres += [(t + a, t + min(b, d - .1), x) for a, b, x in st if a < d]
        t += d
        print(f"{i:2d} {genre:6s} {d:6.1f} s", flush=True)
    (TRAV / "liste.txt").write_text("".join(f"file '{f}'\n" for f in fichiers), encoding="utf-8")
    brut = TRAV / "brut.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(TRAV / "liste.txt"), "-c", "copy", str(brut)], check=True)
    # sous-titres : fichier .srt fourni a part, et version incrustee (style ASS)
    srt = SORTIE.with_suffix(".srt")
    def ts(x):
        return f"{int(x // 3600):02d}:{int(x % 3600 // 60):02d}:{int(x % 60):02d},{int(round(x % 1 * 1000)):03d}"
    srt.write_text("".join(f"{k}\n{ts(a)} --> {ts(b)}\n{x}\n\n" for k, (a, b, x) in enumerate(sous_titres, 1)), encoding="utf-8")
    ass = TRAV / "sous_titres.ass"
    ass.write_text(
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 0\n\n[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: Defaut,Noto Sans,40,&H00FFFFFF,&H00FFFFFF,&H28111418,&H28111418,0,0,0,0,100,100,0,0,3,14,0,2,160,160,70,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        + "".join(f"Dialogue: 0,{ass_temps(a)},{ass_temps(b)},Defaut,,0,0,0,,{x}\n" for a, b, x in sous_titres), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(brut), "-vf", f"ass={ass}", "-c:v", "libx264", "-preset", "medium",
                    "-crf", "20", "-movflags", "+faststart", str(SORTIE)], check=True)
    print(f"video : {t / 60:.1f} min, {len(sous_titres)} sous-titres -> {SORTIE.name}")


main()
