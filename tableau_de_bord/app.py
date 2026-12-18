"""Tableau de bord GraphSOC : supervision temps reel, investigation et pilotage."""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from graphsoc import analyse_graphe, audit, bases, config as c  # noqa: E402
from graphsoc.referentiel import FAMILLES, GRAVITES  # noqa: E402

BLEU, ORANGE, AQUA, GRIS, ENCRE, ENCRE2 = "#338ced", "#e76624", "#00a888", "#3a414b", "#efefef", "#9c9c9c"
ETAT = {4: ("#eb6263", "⛔"), 3: ("#e76624", "▲"), 2: ("#d28e05", "●"), 1: ("#9c9c9c", "○")}
st.set_page_config("GraphSOC", "🛡️", layout="wide")
st.html("""<style>
[data-testid=stMetric]{background:#191d23;border:1px solid #2a3038;border-radius:8px;padding:12px 16px}
.block-container{padding-top:2.6rem} h1{font-size:1.6rem!important}</style>""")


@st.cache_resource
def connexions():
    return bases.mongo(), bases.redis(), bases.neo4j(), bases.cassandra()


db, r, neo, cass = connexions()


def style(f, h=300, titre=None):
    f.update_layout(height=h, margin=dict(l=8, r=8, t=64 if titre and len(f.data) > 1 else 40 if titre else 8, b=8), paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)", font=dict(color=ENCRE2, size=12), hovermode="closest",
                    title=dict(text=titre or "", font=dict(color=ENCRE, size=14), y=.98, yanchor="top", x=0),
                    legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0), bargap=.35)
    f.update_xaxes(gridcolor="#242a32", zeroline=False)
    f.update_yaxes(gridcolor="#242a32", zeroline=False)
    return f


def montrer(f, cle):
    st.plotly_chart(f, width="stretch", config={"displayModeBar": False}, key=cle)


def barres(noms, valeurs, titre, cle, unite="alertes"):
    f = go.Figure(go.Bar(x=valeurs, y=noms, orientation="h", marker=dict(color=BLEU, cornerradius=4),
                         text=[f"{v:,.0f}".replace(",", " ") for v in valeurs], textposition="outside", cliponaxis=False,
                         textfont=dict(color=ENCRE), hovertemplate="%{y} : %{x} " + unite + "<extra></extra>"))
    f.update_yaxes(autorange="reversed", showgrid=False, type="category")
    f.update_xaxes(visible=False, range=[0, max(valeurs, default=1) * 1.25])
    montrer(style(f, 60 + 34 * max(3, len(noms)), titre), cle)


def nb(x):
    return f"{int(x or 0):,}".replace(",", " ")


# ------------------------------------------------------------------- filtres
st.title("🛡️ GraphSOC")
jours = sorted({d["_id"].split("|")[1] for d in db.incidents.find({}, {"_id": 1})}, reverse=True)
f1, f2, f3, f4, f5 = st.columns([2, 3, 2, 1.3, 1.1], vertical_alignment="bottom")
jour = f1.selectbox("Jour de capture", jours or ["aucune donnée"])
familles = f2.multiselect("Familles", list(FAMILLES), placeholder="Toutes", format_func=lambda k: FAMILLES[k][0])
gmin = f3.select_slider("Gravité minimale", [1, 2, 3, 4], 1, format_func=GRAVITES.get)
direct = f4.toggle("Temps réel", True)
f5.button("↻ Actualiser", help="Recalcule tous les onglets", width="stretch")
if not jours:
    st.info("Aucune alerte pour l'instant. Lancez le rejoueur : "
            "`docker compose run --rm outils python3 -m graphsoc.rejoueur --jour 2017-07-06 --debit 1000`")
debut = dt.datetime.fromisoformat(jour) if jours else dt.datetime(2017, 7, 3)
FILTRE = {"premiere": {"$gte": debut, "$lt": debut + dt.timedelta(days=1)}, "gravite": {"$gte": gmin}}
if familles:
    FILTRE["famille"] = {"$in": familles}

ONGLETS = ["Supervision", "Investigation", "Pilotage RSSI", "Performances", "Audit"]
voulu = st.query_params.get("onglet")          # lien direct : http://localhost:8501/?onglet=Audit
o1, o2, o3, o4, o5 = st.tabs(ONGLETS, default=voulu if voulu in ONGLETS else None)


@st.fragment(run_every=3 if direct and not jours else None)
def guetter_premiere_alerte():
    """Tant qu'aucune alerte n'existe, surveille MongoDB et recharge la page des la premiere."""
    if not jours and db.incidents.estimated_document_count():
        st.rerun(scope="app")


guetter_premiere_alerte()


# --------------------------------------------------------------- supervision
@st.fragment(run_every=2 if direct else None)
def supervision():
    lot = json.loads(r.get("dernier:lot") or "{}")
    recents = list(db.lots.find({"fin": {"$gt": time.time() - 15}}, {"flux": 1, "debut": 1, "fin": 1}))
    debit = sum(x["flux"] for x in recents) / max(1, max(x["fin"] for x in recents) - min(x["debut"] for x in recents)) if recents else 0
    k = st.columns(5)
    k[0].metric("Flux analysés", nb(r.get("compteur:flux")))
    k[1].metric("Débit actuel (flux/s)", nb(debit))
    k[2].metric("Alertes (filtre)", nb(db.alertes.count_documents(FILTRE)))
    k[3].metric("Dont critiques", nb(db.alertes.count_documents(FILTRE | {"gravite": 4})))
    k[4].metric("Délai flux → alerte", f"{lot['latence_alerte_p50_ms'] / 1000:.2f} s" if lot else "–",
                help="Médiane du dernier micro-lot")
    g, d = st.columns([3, 2])
    with g:
        lignes = cass.execute("SELECT minute, famille, flux FROM activite_par_minute WHERE jour=%s", (debut.date(),))
        a = pd.DataFrame(lignes, columns=["minute", "famille", "flux"])
        f = go.Figure()
        if len(a):
            a["type"] = a.famille.eq("NORMAL").map({True: "Trafic normal", False: "Trafic suspect"})
            p = a.pivot_table(index="minute", columns="type", values="flux", aggfunc="sum").fillna(0)
            p = p.reindex(pd.date_range(p.index.min(), p.index.max(), freq="min"), fill_value=0)
            for nom, coul in (("Trafic normal", BLEU), ("Trafic suspect", ORANGE)):
                if nom in p:
                    f.add_scatter(x=p.index, y=p[nom], name=nom, mode="lines", line=dict(color=coul, width=2))
        style(f, 330, "Activité du réseau (flux par minute, heure UTC de la capture)").update_layout(hovermode="x unified")
        f.update_yaxes(rangemode="tozero")
        montrer(f, "act")
    with d:
        x = list(db.alertes.aggregate([{"$match": FILTRE}, {"$group": {"_id": "$famille", "n": {"$sum": 1}}}, {"$sort": {"n": -1}}]))
        barres([FAMILLES[i["_id"]][0] for i in x], [i["n"] for i in x], "Alertes par famille", "fam")
    st.markdown("**Dernières alertes**")
    t = [{"Gravité": f"{ETAT[a['gravite']][1]} {GRAVITES[a['gravite']]}", "Heure (UTC)": a["premiere"].strftime("%H:%M:%S"),
          "Famille": a["libelle"], "Source": a["src_ip"], "Cible": a["dst_ip"],
          "Technique": f"{a['technique']['id']} {a['technique']['nom']}", "Flux": a["nb_flux"],
          "Score": a.get("score"), "Couches": ", ".join(a["couches"]), "Statut": a["statut"]}
         for a in db.alertes.find(FILTRE).sort("premiere", -1).limit(100)]
    st.dataframe(pd.DataFrame(t), hide_index=True, width="stretch", height=330,
                 column_config={"Score": st.column_config.ProgressColumn(min_value=0, max_value=1, format="%.2f")})


with o1:
    supervision()

# ------------------------------------------------------------- investigation
with o2:
    inc = list(db.incidents.find({"_id": {"$regex": f"\\|{jour}$"}}).sort([("nb_flux", -1), ("gravite", -1)]).limit(50))
    if inc:
        def libelle(i):
            return f"{ETAT[i['gravite']][1]} {i['src_ip']} · {len(i['tactiques'])} tactique(s) · {len(i['cibles'])} cible(s)"
        ch, act = st.columns([3, 2], vertical_alignment="bottom")
        i = ch.selectbox("Incident (regroupé par machine source)", inc, format_func=libelle,
                         key=f"incident_{inc[0]['_id']}")    # suit l'incident le plus important
        ip = i["src_ip"]
        with act.popover("Actions de l'analyste"):
            statut = st.radio("Qualifier les alertes de cette source", ["en_cours", "confirmee", "faux_positif"], horizontal=True)
            if st.button("Enregistrer la qualification"):
                n = db.alertes.update_many({"src_ip": ip, **{"premiere": FILTRE["premiere"]}}, {"$set": {"statut": statut}}).modified_count
                st.success(f"{n} alerte(s) mises à jour")
            if st.button(f"Ajouter {ip} à la liste noire Redis"):
                r.sadd("liste_noire", ip)
                st.success("Ajoutée : les prochains flux de cette IP lèveront une alerte")
        with neo.session() as s:
            rayon = s.run(analyse_graphe.RAYON, ip=ip).single()
            ar = s.run("""MATCH (a:Hote {ip:$ip})-[e:CONNECTE]->(b:Hote) WHERE e.suspects>0
                          RETURN a.ip AS a,b.ip AS b,e.suspects AS n,a.interne AS ai,b.interne AS bi,b.nom AS nom ORDER BY n DESC LIMIT 40
                          UNION MATCH (a:Hote)-[e:CONNECTE]->(b:Hote {ip:$ip}) WHERE e.suspects>0
                          RETURN a.ip AS a,b.ip AS b,e.suspects AS n,a.interne AS ai,b.interne AS bi,b.nom AS nom ORDER BY n DESC LIMIT 40""", ip=ip).data()
            ch_att = analyse_graphe.chemins(s, limite=5)
        k = st.columns(4)
        k[0].metric("Machines touchées", nb(rayon["machines"]))
        k[1].metric("Dont critiques", nb(rayon["critiques"]))
        k[2].metric("Flux suspects", nb(rayon["flux_suspects"]))
        k[3].metric("Tactiques ATT&CK", len(i["tactiques"]), help=", ".join(i["tactiques"]))
        g, d = st.columns([3, 2])
        with g:
            G = nx.DiGraph()
            for e in ar:
                G.add_node(e["a"], interne=e["ai"])
                G.add_node(e["b"], interne=e["bi"])
                G.add_edge(e["a"], e["b"], n=e["n"])
            f = go.Figure()
            if G:
                pos = nx.spring_layout(G, seed=3, k=1.1)
                for a, b, e in G.edges(data=True):
                    f.add_annotation(x=pos[b][0], y=pos[b][1], ax=pos[a][0], ay=pos[a][1], xref="x", yref="y", axref="x", ayref="y",
                                     showarrow=True, arrowhead=2, arrowsize=1, arrowcolor="#59626e", standoff=10, startstandoff=10,
                                     arrowwidth=1 + min(3, len(str(e["n"])) / 2), text="")
                for nom, coul, test in (("Machine étudiée", ORANGE, lambda n: n == ip),
                                        ("Machine interne", BLEU, lambda n: n != ip and G.nodes[n]["interne"]),
                                        ("Hôte externe", AQUA, lambda n: n != ip and not G.nodes[n]["interne"])):
                    ns = [n for n in G if test(n)]
                    if ns:
                        f.add_scatter(x=[pos[n][0] for n in ns], y=[pos[n][1] for n in ns], mode="markers+text", name=nom, text=ns,
                                      textposition="top center", textfont=dict(color=ENCRE, size=11), cliponaxis=False,
                                      marker=dict(size=18, color=coul, line=dict(color="#111418", width=2)),
                                      hovertemplate="%{text}<extra></extra>")
            style(f, 440, f"Relations suspectes de {ip} (Neo4j)")
            f.update_xaxes(visible=False)
            f.update_yaxes(visible=False)
            montrer(f, "graphe")
        with d:
            st.markdown("**Pourquoi cette alerte ?** Variables qui ont le plus pesé (SHAP)")
            e = db.alertes.find_one({"src_ip": ip, "premiere": FILTRE["premiere"], "explication.0": {"$exists": True}}, sort=[("score", -1)])
            if e:
                x = pd.DataFrame(e["explication"])
                f = go.Figure(go.Bar(x=x.poids, y=x.variable, orientation="h", marker=dict(color=BLEU, cornerradius=4),
                                     customdata=x.valeur, hovertemplate="%{y} = %{customdata:.3g}<br>poids %{x:.2f}<extra></extra>",
                                     text=[f"{v:.3g}" for v in x.valeur], textposition="outside", textfont=dict(color=ENCRE), cliponaxis=False))
                f.update_yaxes(autorange="reversed", showgrid=False)
                f.update_xaxes(visible=False, range=[0, max(x.poids.max() * 1.3, .01)])
                montrer(style(f, 230, f"{e['libelle']} (valeur observée à droite)"), "shap")
            else:
                st.caption("Alerte levée par une règle seule : pas d'explication du modèle.")
            st.markdown("**Chemins d'attaque** (externe → interne → interne)")
            for x in ch_att:
                st.code(" → ".join(x["hotes"]), language=None, wrap_lines=True)
            if not ch_att:
                st.caption("Aucun chemin reconstitué.")
        st.markdown("**Journal des flux de cette source** (Cassandra)")
        a, b = st.columns(2)
        h0 = a.time_input("De", i["premiere"].time(), step=300)
        h1 = b.time_input("À", min(i["derniere"] + dt.timedelta(minutes=1), debut + dt.timedelta(hours=23, minutes=59)).time(), step=300)
        rows = cass.execute("SELECT ts,dst_ip,dst_port,octets_aller,octets_retour,famille_predite,score FROM flux_par_source "
                            "WHERE src_ip=%s AND jour=%s AND ts>=%s AND ts<=%s LIMIT 500",
                            (ip, debut.date(), dt.datetime.combine(debut, h0), dt.datetime.combine(debut, h1)))
        st.dataframe(pd.DataFrame(list(rows)), hide_index=True, width="stretch", height=240)

# ------------------------------------------------------------------ pilotage
with o3:
    k = st.columns(4)
    base = list(db.alertes.aggregate([{"$match": FILTRE}, {"$group": {
        "_id": None, "n": {"$sum": 1}, "fp": {"$sum": {"$cond": [{"$eq": ["$nb_flux_reellement_malveillants", 0]}, 1, 0]}},
        "lat": {"$avg": "$latence_ms"}, "q": {"$sum": {"$cond": [{"$eq": ["$statut", "nouvelle"]}, 0, 1]}}}}]))
    b = base[0] if base else dict(n=0, fp=0, lat=0, q=0)
    k[0].metric("Alertes", nb(b["n"]))
    k[1].metric("Fausses alertes", f"{100 * b['fp'] / b['n']:.1f} %" if b["n"] else "–", help="Alertes sans aucun flux étiqueté malveillant dans CIC-IDS2017. Mesurable ici seulement parce que le trafic est rejoué.")
    k[2].metric("Délai moyen de détection", f"{(b['lat'] or 0) / 1000:.2f} s")
    k[3].metric("Alertes traitées", nb(b["q"]))
    g, d = st.columns(2)
    with g:
        x = list(db.alertes.aggregate([{"$match": FILTRE}, {"$group": {"_id": "$src_ip", "n": {"$sum": 1}}}, {"$sort": {"n": -1}}, {"$limit": 8}]))
        barres([i["_id"] for i in x], [i["n"] for i in x], "Sources les plus alertées", "src")
    with d:
        x = list(db.alertes.aggregate([{"$match": FILTRE}, {"$unwind": "$couches"}, {"$group": {
            "_id": "$couches", "n": {"$sum": 1}, "fp": {"$sum": {"$cond": [{"$eq": ["$nb_flux_reellement_malveillants", 0]}, 1, 0]}}}}, {"$sort": {"n": -1}}]))
        st.markdown("**Fiabilité de chaque couche de détection**")
        st.dataframe(pd.DataFrame([{"Couche": {"modele": "Modèle", "regle": "Règles", "cti": "Renseignement (CTI)"}[i["_id"]], "Alertes": i["n"],
                                    "Fausses alertes": f"{100 * i['fp'] / i['n']:.1f} %"} for i in x]), hide_index=True, width="stretch")
    st.markdown("**Couverture MITRE ATT&CK** : heure × technique")
    x = list(db.alertes.aggregate([{"$match": FILTRE}, {"$group": {"_id": {"h": {"$hour": "$premiere"}, "t": "$technique.id", "n": "$technique.nom"}, "n": {"$sum": 1}}}]))
    if x:
        p = pd.DataFrame([{"h": i["_id"]["h"], "t": f"{i['_id']['t']} {i['_id']['n']}", "n": i["n"]} for i in x]).pivot_table(index="t", columns="h", values="n", aggfunc="sum")
        toutes = sorted({f"{v[1]} {v[2]}" for v in FAMILLES.values()})
        p = p.reindex(index=toutes, columns=range(int(p.columns.min()), int(p.columns.max()) + 1))
        f = go.Figure(go.Heatmap(z=p.values, x=[f"{h} h" for h in p.columns], y=p.index, xgap=2, ygap=2, texttemplate="%{z}",
                                 colorscale=[[0, "#16324f"], [1, "#6db3f8"]], colorbar=dict(title="alertes", thickness=10),
                                 hovertemplate="%{y}<br>%{x} : %{z} alertes<extra></extra>", hoverongaps=False))
        montrer(style(f, 330), "attck")
        st.caption("Une ligne vide est une technique suivie par la plateforme mais non observée ce jour-là.")

# -------------------------------------------------------------- performances
with o4:
    L = pd.DataFrame(list(db.lots.find({}, {"_id": 0}).sort("debut", -1).limit(300)))
    if len(L):
        L = L.iloc[::-1]
        L["t"] = pd.to_datetime(L.debut, unit="s", utc=True)
        g, d = st.columns(2)
        with g:
            f = go.Figure(go.Scatter(x=L.t, y=L.latence_alerte_p50_ms / 1000, mode="lines", line=dict(color=BLEU, width=2),
                                     hovertemplate="%{y:.2f} s<extra></extra>"))
            f.add_hline(y=3, line=dict(color=ENCRE2, dash="dash", width=1), annotation_text="objectif : 3 s")
            f.update_yaxes(rangemode="tozero")
            montrer(style(f, 300, "Délai médian flux → alerte (s)"), "lat")
        with d:
            f = go.Figure(go.Scatter(x=L.t, y=L.flux / (L.fin - L.debut), mode="lines", line=dict(color=BLEU, width=2),
                                     hovertemplate="%{y:.0f} flux/s<extra></extra>"))
            f.update_yaxes(rangemode="tozero")
            montrer(style(f, 300, "Vitesse de traitement par micro-lot (flux/s)"), "deb")
        st.dataframe(L[["t", "flux", "nouvelles_alertes", "lecture_s", "detection_s", "alertes_s", "bases_s", "latence_alerte_max_ms"]].iloc[::-1],
                     hide_index=True, width="stretch", height=260)

# --------------------------------------------------------------------- audit
with o5:
    st.markdown("Chaque lot d'alertes est résumé par un arbre de Merkle, puis chaîné au bloc précédent (SHA-256). "
                "Modifier ou supprimer une alerte scellée se voit immédiatement.")
    a, b = st.columns(2)
    if a.button("Sceller les nouvelles alertes"):
        st.success(f"{audit.sceller(db)} bloc(s) créé(s)")
    if b.button("Vérifier le registre"):
        err = audit.verifier(db)
        if err:
            st.error("\n\n".join(err))
        else:
            st.success(f"Registre intègre : {db.registre.count_documents({})} bloc(s)")
    st.dataframe(pd.DataFrame(list(db.registre.find({}, {"alertes": 0}).sort("_id", -1).limit(50))), hide_index=True, width="stretch")
