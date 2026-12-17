"""Familles d'attaque, correspondance MITRE ATT&CK et gravites."""

NORMAL = "NORMAL"
# famille -> (libelle, technique, nom officiel, tactique, gravite de base sur 4)
FAMILLES = {
    "DOS": ("Déni de service", "T1499", "Endpoint Denial of Service", "Impact", 3),
    "DDOS": ("Déni de service distribué", "T1498", "Network Denial of Service", "Impact", 4),
    "SCAN": ("Balayage de ports externe", "T1046", "Network Service Discovery", "Discovery", 2),
    "SCAN_INTERNE": ("Découverte interne", "T1046",
                     "Network Service Discovery", "Discovery", 4),
    "FORCE_BRUTE": ("Force brute FTP / SSH", "T1110", "Brute Force", "Credential Access", 3),
    "EXPLOIT": ("Exploitation (web, Heartbleed)", "T1190", "Exploit Public-Facing Application",
                "Initial Access", 4),
    "BOTNET": ("Commande et contrôle (botnet)", "T1071", "Application Layer Protocol",
               "Command and Control", 4),
    "INFILTRATION": ("Infiltration par fichier piégé", "T1204", "User Execution", "Execution", 4),
    "LISTE_NOIRE": ("Contact avec une IP malveillante connue", "T1071", "Application Layer Protocol",
                    "Command and Control", 3),
}
GRAVITES = {1: "basse", 2: "moyenne", 3: "haute", 4: "critique"}


def famille(etiquette: str) -> str:
    """Famille d'une etiquette CIC-IDS2017 corrigee (hors suffixe « - Attempted »)."""
    x = etiquette.upper()
    if x.startswith("BENIGN"):
        return NORMAL
    if "INFILTRATION" in x:
        return "SCAN_INTERNE" if "PORTSCAN" in x.replace(" ", "") else "INFILTRATION"
    if "DDOS" in x:
        return "DDOS"
    if x.startswith("DOS"):
        return "DOS"
    if "PORTSCAN" in x.replace(" ", ""):
        return "SCAN"
    if "PATATOR" in x:
        return "FORCE_BRUTE"
    if x.startswith("WEB") or "HEARTBLEED" in x:
        return "EXPLOIT"
    if x.startswith("BOT"):
        return "BOTNET"
    raise ValueError(f"etiquette inconnue : {etiquette}")


def est_interne(ip: str) -> bool:
    """Reseau de l'entreprise simulee dans CIC-IDS2017."""
    return ip.startswith("192.168.10.")
