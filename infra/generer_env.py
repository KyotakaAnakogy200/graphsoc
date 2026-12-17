"""Cree .env a partir de .env.example avec des mots de passe aleatoires."""
import secrets
from pathlib import Path

racine = Path(__file__).resolve().parents[1]
cible = racine / ".env"
if cible.exists():
    raise SystemExit(".env existe deja : rien n'est modifie")
lignes = [l.split("=")[0] + "=" + secrets.token_urlsafe(18) if l.endswith("=a_remplacer") else l
          for l in (racine / ".env.example").read_text(encoding="utf-8").splitlines()[1:]]
cible.write_text("\n".join(lignes) + "\n", encoding="utf-8", newline="\n")
print("Fichier .env cree")
