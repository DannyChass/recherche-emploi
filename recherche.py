"""Recherche d'emploi multi-sources avec tri selon votre profil.

Utilisation :
    python recherche.py                         lance la recherche et ouvre le rapport
    python recherche.py --sans-ouvrir           idem sans ouvrir le navigateur
    python recherche.py --sources remotive      n'interroge que certaines sources
    python recherche.py statut <id> postulé     suit une candidature (nouvelle, vue, postulé, entretien, refus, ignorée)
    python recherche.py suivi [statut]          liste l'historique des offres
"""
from __future__ import annotations

import argparse
import sys
import tomllib
import webbrowser
from datetime import date
from pathlib import Path

from emploi.outils import ErreurAPI, charger_env
from emploi.rapport import exporter_csv, generer_html
from emploi.scoring import dedoublonner, exclue, noter
from emploi.sources import SOURCES
from emploi.stockage import STATUTS, Historique

RACINE = Path(__file__).resolve().parent
BASE = RACINE / "data" / "historique.db"


def lancer_recherche(args) -> int:
    profil = tomllib.loads(Path(args.profil).read_text(encoding="utf-8"))
    actives = args.sources or [nom for nom, actif in profil.get("sources", {}).items() if actif]
    if not actives:
        print("Aucune source activée dans [sources] du profil.")
        return 1

    brutes = []
    for nom in actives:
        if nom not in SOURCES:
            print(f"  ✗ source inconnue : {nom} (disponibles : {', '.join(SOURCES)})")
            continue
        print(f"→ {nom}…", end=" ", flush=True)
        try:
            offres = SOURCES[nom](profil)
            print(f"{len(offres)} offres")
            brutes.extend(offres)
        except ErreurAPI as e:
            print(f"ignorée — {e}")

    uniques = dedoublonner(brutes)
    gardees, exclusions = [], 0
    for o in uniques:
        if exclue(o, profil):
            exclusions += 1
            continue
        noter(o, profil)
        gardees.append(o)

    historique = Historique(BASE)
    historique.enregistrer(gardees)
    seuil = profil.get("filtres", {}).get("score_minimum", 0)
    finales = sorted((o for o in gardees if o.score >= seuil and o.statut != "ignorée"),
                     key=lambda o: o.score, reverse=True)

    dossier = RACINE / "rapports"
    dossier.mkdir(exist_ok=True)
    nom = f"offres_{date.today().isoformat()}"
    stats = {
        "récupérées": len(brutes), "doublons retirés": len(brutes) - len(uniques),
        "exclues": exclusions, f"score ≥ {seuil}": len(finales),
        "nouvelles": sum(o.nouvelle for o in finales),
    }
    generer_html(finales, dossier / f"{nom}.html", stats)
    exporter_csv(finales, dossier / f"{nom}.csv")

    print("\n" + " | ".join(f"{k} : {v}" for k, v in stats.items()))
    for o in finales[:10]:
        marque = "★" if o.nouvelle else " "
        print(f" {marque} {o.score:>3}  {o.titre[:55]:<55}  {o.entreprise[:25]}")
    print(f"\nRapport : {dossier / (nom + '.html')}")
    if not args.sans_ouvrir and finales:
        webbrowser.open((dossier / f"{nom}.html").as_uri())
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # accents dans la console Windows
    charger_env(RACINE / ".env")

    p = argparse.ArgumentParser(description="Recherche d'emploi multi-sources")
    sous = p.add_subparsers(dest="commande")
    st = sous.add_parser("statut", help="changer le statut d'une offre")
    st.add_argument("uid")
    st.add_argument("statut", choices=STATUTS)
    sv = sous.add_parser("suivi", help="lister l'historique")
    sv.add_argument("statut", nargs="?", choices=STATUTS)
    p.add_argument("--profil", default=str(RACINE / "profil.toml"))
    p.add_argument("--sources", nargs="+", help="ex. : --sources france_travail adzuna")
    p.add_argument("--sans-ouvrir", action="store_true")
    args = p.parse_args()

    if args.commande == "statut":
        ok = Historique(BASE).changer_statut(args.uid, args.statut)
        print("Statut mis à jour." if ok else "Identifiant introuvable.")
        return 0 if ok else 1
    if args.commande == "suivi":
        for uid, statut, score, titre, entreprise, url in Historique(BASE).lister(args.statut):
            print(f"{score:>3}  {statut:<10} {titre[:50]:<50} {entreprise[:20]:<20} {uid}")
        return 0
    return lancer_recherche(args)


if __name__ == "__main__":
    sys.exit(main())
