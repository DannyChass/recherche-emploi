"""API Jooble — agrégateur d'offres. Clé gratuite sur demande : https://jooble.org/api/about"""
from __future__ import annotations

import os
import time

from ..modele import Offre
from ..outils import ErreurAPI, extraire_salaire_annuel, nettoyer_html, parser_date, requete

URL = "https://fr.jooble.org/api/{cle}"
PAGES_MAX = 3
RAYONS = (0, 4, 8, 16, 26, 40, 80)  # valeurs acceptées par Jooble (km)


def rechercher(profil: dict) -> list[Offre]:
    cle = os.environ.get("JOOBLE_API_KEY")
    if not cle:
        raise ErreurAPI("JOOBLE_API_KEY absent du fichier .env")
    r = profil["recherche"]
    rayon = next((x for x in RAYONS if x >= r.get("rayon_km", 0)), 80)
    offres: list[Offre] = []
    for mot in r["mots_cles"]:
        for page in range(1, PAGES_MAX + 1):
            rep = requete(URL.format(cle=cle), methode="POST", corps_json={
                "keywords": mot,
                "location": r.get("localisation", ""),
                "radius": str(rayon),
                "page": str(page),
            })
            resultats = (rep or {}).get("jobs", [])
            offres.extend(_convertir(o) for o in resultats)
            time.sleep(0.3)
            if not resultats:
                break
    return offres


def _convertir(o: dict) -> Offre:
    salaire = o.get("salary", "")
    smin, smax = extraire_salaire_annuel(salaire)
    return Offre(
        source="Jooble",
        id_source=str(o.get("id") or o.get("link")),
        titre=nettoyer_html(o.get("title", "")),
        entreprise=o.get("company", "") or "Non communiqué",
        lieu=o.get("location", ""),
        url=o.get("link", ""),
        description=nettoyer_html(o.get("snippet", "")),
        date_publication=parser_date(o.get("updated")),
        type_contrat=o.get("type", ""),
        salaire_texte=salaire,
        salaire_min=smin,
        salaire_max=smax,
    )
