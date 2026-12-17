"""Couche 1 : regles a seuils, appliquees aux compteurs de la fenetre glissante de 5 minutes.

Les seuils sont fixes a priori (ordres de grandeur usuels d'un SOC), pas ajustes sur les donnees.
"""
import numpy as np

SEUIL_PORTS_PAIRE = 100       # ports differents essayes sur une meme machine
SEUIL_SERVICES_SRC = 200      # services differents contactes par une machine interne
SEUIL_ESSAIS_AUTH = 30        # connexions vers un meme service d'authentification
SEUIL_INONDATION = 1000       # connexions d'une source vers une meme cible web
PORTS_AUTH, PORTS_WEB = (21, 22, 23, 3389), (80, 443, 8080)


def appliquer(X, col, src_interne, dst_interne, port) -> np.ndarray:
    """Renvoie la famille detectee par regle pour chaque flux, ou '' si aucune."""
    def v(nom):
        return X[:, col[nom]]

    port = np.asarray(port)
    conditions = [
        src_interne & dst_interne & ((v("g_services_paire") >= SEUIL_PORTS_PAIRE)
                                     | (v("g_deg_services_src") >= SEUIL_SERVICES_SRC)),
        v("g_services_paire") >= SEUIL_PORTS_PAIRE,
        np.isin(port, PORTS_AUTH) & (v("t_flux_paire") >= SEUIL_ESSAIS_AUTH),
        np.isin(port, PORTS_WEB) & (v("t_flux_paire") >= SEUIL_INONDATION),
    ]
    return np.select(conditions, ["SCAN_INTERNE", "SCAN", "FORCE_BRUTE", "DOS"], default="")
