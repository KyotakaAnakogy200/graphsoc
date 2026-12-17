"""Registre d'audit infalsifiable des alertes : arbre de Merkle par lot et blocs chaines (SHA-256).

Il s'agit d'une blockchain privee a un seul noeud : toute modification posterieure d'une alerte
scellee est detectee, mais il n'y a pas de consensus entre plusieurs acteurs.
  python3 -m graphsoc.audit sceller | verifier
"""
import datetime as dt
import hashlib
import json
import sys

# champs figes a la creation de l'alerte (le statut et les compteurs evoluent ensuite)
CHAMPS = ("_id", "src_ip", "dst_ip", "famille", "premiere", "technique", "creee_le")


def h(x: str) -> str:
    return hashlib.sha256(x.encode()).hexdigest()


def feuille(alerte: dict) -> str:
    return h("\x00" + json.dumps({k: alerte.get(k) for k in CHAMPS}, sort_keys=True, default=str))


def racine(feuilles: list[str]) -> str:
    """Les prefixes 0 (feuille) et 1 (noeud) empechent de faire passer un noeud pour une feuille."""
    n = list(feuilles) or [h("")]
    while len(n) > 1:
        n = [h("\x01" + n[i] + n[i + 1]) if i + 1 < len(n) else n[i] for i in range(0, len(n), 2)]
    return n[0]


def empreinte(bloc: dict) -> str:
    return h(json.dumps({k: bloc[k] for k in ("_id", "precedent", "racine", "nb", "date")}, sort_keys=True))


def sceller(db, taille: int = 256) -> int:
    dernier = db.registre.find_one(sort=[("_id", -1)])
    n, prec, crees = (dernier["_id"] + 1, dernier["empreinte"], 0) if dernier else (0, "0" * 64, 0)
    while True:
        lot = list(db.alertes.find({"bloc": {"$exists": False}}).sort([("creee_le", 1), ("_id", 1)]).limit(taille))
        if not lot:
            return crees
        bloc = {"_id": n, "precedent": prec, "racine": racine([feuille(a) for a in lot]), "nb": len(lot),
                "date": dt.datetime.now(dt.timezone.utc).isoformat(), "alertes": [a["_id"] for a in lot]}
        bloc["empreinte"] = empreinte(bloc)
        db.registre.insert_one(bloc)
        db.alertes.update_many({"_id": {"$in": bloc["alertes"]}}, {"$set": {"bloc": n}})
        n, prec, crees = n + 1, bloc["empreinte"], crees + 1


def verifier(db) -> list[str]:
    erreurs, prec = [], "0" * 64
    for b in db.registre.find().sort("_id", 1):
        docs = {a["_id"]: a for a in db.alertes.find({"_id": {"$in": b["alertes"]}})}
        if b["precedent"] != prec:
            erreurs.append(f"bloc {b['_id']} : chaine rompue")
        if empreinte(b) != b["empreinte"]:
            erreurs.append(f"bloc {b['_id']} : en-tete modifie")
        absentes = [i for i in b["alertes"] if i not in docs]
        if absentes:
            erreurs.append(f"bloc {b['_id']} : {len(absentes)} alerte(s) supprimee(s)")
        elif racine([feuille(docs[i]) for i in b["alertes"]]) != b["racine"]:
            erreurs.append(f"bloc {b['_id']} : alerte modifiee")
        prec = b["empreinte"]
    return erreurs


if __name__ == "__main__":
    from graphsoc import bases
    db = bases.mongo()
    if sys.argv[1:] == ["sceller"]:
        print(f"{sceller(db)} bloc(s) cree(s)")
    else:
        err = verifier(db)
        print("\n".join(err) or f"registre integre : {db.registre.count_documents({})} bloc(s) verifies")
        sys.exit(bool(err))
