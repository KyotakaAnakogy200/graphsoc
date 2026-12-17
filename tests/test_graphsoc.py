"""Tests unitaires (sans base de donnees) : python3 -m pytest -q tests"""
import numpy as np
import pytest

from graphsoc import audit, regles
from graphsoc.etat_graphe import VARS_G, VARS_T, EtatGraphe
from graphsoc.referentiel import FAMILLES, famille

COL = {n: i for i, n in enumerate(VARS_T + VARS_G)}


def flux_aleatoires(n=3000, graine=0):
    g = np.random.default_rng(graine)
    t = np.sort(g.uniform(0, 2000, n)).tolist()
    s = [f"10.0.0.{i}" for i in g.integers(0, 12, n)]
    d = [f"10.0.1.{i}" for i in g.integers(0, 15, n)]
    return t, s, d, g.integers(1, 50, n).tolist(), g.integers(0, 900, n).tolist(), (g.random(n) < .3).tolist()


def test_fenetre_glissante_egale_recalcul_naif():
    t, s, d, p, o, e = flux_aleatoires()
    X = EtatGraphe().observer_lot(t, s, d, p, o, e)
    for i in range(0, len(t), 97):
        f = [j for j in range(i + 1) if t[j] >= t[i] - 300]
        src = [j for j in f if s[j] == s[i]]
        assert X[i, COL["t_flux_src"]] == len(src)
        assert X[i, COL["g_deg_sortant_src"]] == len({d[j] for j in src})
        assert X[i, COL["g_deg_services_src"]] == len({(d[j], p[j]) for j in src})
        assert X[i, COL["g_deg_entrant_dst"]] == len({s[j] for j in f if d[j] == d[i]})
        assert X[i, COL["g_services_paire"]] == len({p[j] for j in src if d[j] == d[i]})
        assert X[i, COL["t_echecs_src"]] == pytest.approx(np.mean([e[j] for j in src]), abs=1e-6)


def test_causalite_et_parite_lots():
    """Le decoupage en micro-lots et les flux futurs ne changent rien aux variables."""
    a = flux_aleatoires()
    tout = EtatGraphe().observer_lot(*a)
    etat, morceaux = EtatGraphe(), []
    for i in range(0, 1500, 211):
        morceaux.append(etat.observer_lot(*(x[i:min(i + 211, 1500)] for x in a)))
    np.testing.assert_array_equal(np.vstack(morceaux), tout[:1500])


def test_regles():
    X = np.zeros((4, len(COL)))
    X[0, COL["g_services_paire"]] = 500
    X[1, COL["g_services_paire"]] = 500
    X[2, COL["t_flux_paire"]] = 50
    r = regles.appliquer(X, COL, np.array([False, True, False, False]), np.array([True] * 4), [80, 80, 22, 443])
    assert r.tolist() == ["SCAN", "SCAN_INTERNE", "FORCE_BRUTE", ""]


@pytest.mark.parametrize("etiquette,attendu", [
    ("BENIGN", "NORMAL"), ("DoS Hulk", "DOS"), ("DDoS", "DDOS"), ("Infiltration - Portscan", "SCAN_INTERNE"),
    ("Portscan", "SCAN"), ("SSH-Patator", "FORCE_BRUTE"), ("Web Attack - XSS", "EXPLOIT"),
    ("Heartbleed", "EXPLOIT"), ("Botnet", "BOTNET"), ("Infiltration", "INFILTRATION")])
def test_familles(etiquette, attendu):
    assert famille(etiquette) == attendu
    assert attendu == "NORMAL" or attendu in FAMILLES


def test_merkle():
    f = [audit.h(str(i)) for i in range(7)]
    r = audit.racine(f)
    assert r == audit.racine(list(f))
    assert r != audit.racine(f[:3] + [audit.h("x")] + f[4:])
    assert r != audit.racine(f[::-1])
