"""Variables temporelles (T) et de graphe (G), calculees flux par flux sur une fenetre glissante.

Le meme moteur sert a l'entrainement (hors ligne) et au temps reel : les variables sont donc
calculees de la meme maniere dans les deux cas. Le calcul est strictement causal : un flux ne
voit que lui-meme et les flux termines avant lui. Aucune adresse IP n'est donnee au modele.
"""
from __future__ import annotations

import random
from collections import Counter, defaultdict, deque

import igraph as ig
import numpy as np

FENETRE_S = 300      # largeur de la fenetre glissante
INSTANTANE_S = 60    # periode de recalcul des mesures globales (PageRank, Louvain...)

# T : compteurs temporels, calculables sans graphe
VARS_T = ["t_flux_src", "t_flux_dst", "t_flux_paire", "t_echecs_src", "t_octets_src", "t_delai_src"]
# G : structure du graphe hote -> hote et hote -> service
VARS_G = ["g_deg_sortant_src", "g_deg_services_src", "g_deg_entrant_dst", "g_services_paire",
          "g_deg_entrant_src", "g_deg_sortant_dst", "g_arete_nouvelle", "g_nouveaux_voisins_src",
          "g_pagerank_src", "g_pagerank_dst", "g_interm_src", "g_interm_dst",
          "g_meme_communaute", "g_taille_communaute_src"]
NB_T, NB_G = len(VARS_T), len(VARS_G)


def _retirer(d: dict, cle, sous_cle) -> None:
    c = d[cle]
    c[sous_cle] -= 1
    if not c[sous_cle]:
        del c[sous_cle]
        if not c:
            del d[cle]


class EtatGraphe:
    """Etat glissant du graphe de communication."""

    def __init__(self, fenetre: float = FENETRE_S, instantane: float = INSTANTANE_S):
        self.fenetre, self.periode = fenetre, instantane
        self.evts: deque = deque()
        self.sortants = defaultdict(Counter)        # src -> hotes contactes
        self.services = defaultdict(Counter)        # src -> (hote, port) contactes
        self.entrants = defaultdict(Counter)        # dst -> sources
        self.serv_paire = defaultdict(Counter)      # (src, dst) -> ports
        self.n_src, self.n_dst = Counter(), Counter()
        self.echecs, self.octets = Counter(), Counter()
        self.nouveaux = Counter()                   # src -> voisins jamais vus, dans la fenetre
        self.aretes_vues: set = set()               # historique complet des relations
        self.dernier = {}                           # src -> date du flux precedent
        self.maintenant = float("-inf")
        self.prochain = float("-inf")
        self.pr, self.bt, self.com, self.taille = {}, {}, {}, {}

    # ------------------------------------------------------------------ fenetre
    def _expirer(self, limite: float) -> None:
        evts = self.evts
        while evts and evts[0][0] < limite:
            _, s, d, p, o, ech, nouv = evts.popleft()
            _retirer(self.sortants, s, d)
            _retirer(self.services, s, (d, p))
            _retirer(self.entrants, d, s)
            _retirer(self.serv_paire, (s, d), p)
            for compteur, cle, v in ((self.n_src, s, 1), (self.n_dst, d, 1), (self.octets, s, o),
                                     (self.echecs, s, ech), (self.nouveaux, s, nouv)):
                if v:
                    compteur[cle] -= v
                    if compteur[cle] <= 0:
                        del compteur[cle]

    # --------------------------------------------------------- mesures globales
    def _instantane(self) -> None:
        """PageRank, intermediarite et communautes de Louvain sur la fenetre courante."""
        # l'ordre est fixe pour que Louvain et la numerotation soient reproductibles
        aretes = sorted((s, d) for s, dd in self.sortants.items() for d in dd)
        if len(aretes) < 2:
            self.pr, self.bt, self.com, self.taille = {}, {}, {}, {}
            return
        noms = sorted({x for a in aretes for x in a})
        rang = {n: i for i, n in enumerate(noms)}
        g = ig.Graph(n=len(noms), edges=[(rang[s], rang[d]) for s, d in aretes], directed=True)
        n = len(noms)
        pr = g.pagerank(damping=0.85)
        norme = max(1, (n - 1) * (n - 2))
        bt = g.betweenness(directed=True)
        u = g.as_undirected(mode="collapse")
        ig.set_random_number_generator(random.Random(42))     # Louvain visite les noeuds au hasard
        membres = u.community_multilevel().membership
        tailles = Counter(membres)
        # PageRank multiplie par n : comparable entre graphes de tailles differentes
        self.pr = {v: pr[i] * n for v, i in rang.items()}
        self.bt = {v: bt[i] / norme for v, i in rang.items()}
        self.com = {v: membres[i] for v, i in rang.items()}
        self.taille = {v: tailles[membres[i]] / n for v, i in rang.items()}

    # -------------------------------------------------------------- un flux
    def observer(self, t: float, src: str, dst: str, port: int, octets: float, echec: bool) -> tuple:
        # un flux en retard est rattache a l'instant courant : le temps de l'etat ne recule jamais
        t = self.maintenant = max(t, self.maintenant)
        self._expirer(t - self.fenetre)
        if t >= self.prochain:
            self._instantane()
            self.prochain = t + self.periode
        arete = (src, dst)
        nouv = arete not in self.aretes_vues
        if nouv:
            self.aretes_vues.add(arete)
        ech = int(echec)
        self.evts.append((t, src, dst, port, octets, ech, int(nouv)))
        self.sortants[src][dst] += 1
        self.services[src][(dst, port)] += 1
        self.entrants[dst][src] += 1
        sp = self.serv_paire[arete]
        sp[port] += 1
        self.n_src[src] += 1
        self.n_dst[dst] += 1
        if octets:
            self.octets[src] += octets
        if ech:
            self.echecs[src] += 1
        if nouv:
            self.nouveaux[src] += 1
        delai = min(t - self.dernier.get(src, t - self.fenetre), self.fenetre)
        self.dernier[src] = t
        ns = self.n_src[src]
        cs, cd = self.com.get(src), self.com.get(dst)
        return (
            ns, self.n_dst[dst], self.sortants[src][dst], self.echecs.get(src, 0) / ns,
            self.octets.get(src, 0), delai,
            len(self.sortants[src]), len(self.services[src]), len(self.entrants[dst]), len(sp),
            len(self.entrants[src]) if src in self.entrants else 0,
            len(self.sortants[dst]) if dst in self.sortants else 0,
            int(nouv), self.nouveaux.get(src, 0),
            self.pr.get(src, 0.0), self.pr.get(dst, 0.0), self.bt.get(src, 0.0), self.bt.get(dst, 0.0),
            -1 if cs is None or cd is None else int(cs == cd), self.taille.get(src, 0.0),
        )

    def observer_lot(self, t, src, dst, port, octets, echec) -> np.ndarray:
        """Traite un lot deja trie par date de fin ; renvoie une matrice (n, T + G)."""
        obs = self.observer
        sortie = np.empty((len(t), NB_T + NB_G), dtype=np.float32)
        for i, args in enumerate(zip(t, src, dst, port, octets, echec)):
            sortie[i] = obs(*args)
        return sortie
