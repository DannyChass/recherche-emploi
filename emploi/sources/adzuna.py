"""API Adzuna — agrège des offres de nombreux job boards.
Clé gratuite : https://developer.adzuna.com/"""
from __future__ import annotations

import os
import time

from ..modele import Offre
from ..outils import ErreurAPI, nettoyer_html, parser_date, requete

URL = "https://api.adzuna.com/v1/api/jobs/fr/search/{page}"
PAR_PAGE = 50
PAGES_MAX = 3
CONTRATS = {"permanent": "CDI", "contract": "CDD"}


def rechercher(profil: dict) -> list[Offre]:
    app_id, app_key = os.environ.get("ADZUNA_APP_ID"), os.environ.get("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        raise ErreurAPI("ADZUNA_APP_ID / ADZUNA_APP_KEY absents du fichier .env")
    r = profil["recherche"]
    offres: list[Offre] = []
    for mot in r["mots_cles"]:
        for page in range(1, PAGES_MAX + 1):
            rep = requete(URL.format(page=page), params={
                "app_id": app_id,
                "app_key": app_key,
                "what": mot,
                "where": r.get("localisation"),
                "distance": r.get("rayon_km") if r.get("localisation") else None,
                "max_days_old": r.get("publiees_depuis_jours"),
                "results_per_page": PAR_PAGE,
                "sort_by": "date",
            })
            resultats = (rep or {}).get("results", [])
            offres.extend(_convertir(o) for o in resultats)
            time.sleep(0.3)
            if len(resultats) < PAR_PAGE:
                break
    return offres


def _convertir(o: dict) -> Offre:
    smin, smax = o.get("salary_min"), o.get("salary_max")
    salaire = ""
    if smin or smax:
        salaire = f"{int(smin or smax):,} – {int(smax or smin):,} € / an".replace(",", " ")
        if o.get("salary_is_predicted") == "1":
            salaire += " (estimé)"
    return Offre(
        source="Adzuna",
        id_source=str(o["id"]),
        titre=nettoyer_html(o.get("title", "")),
        entreprise=(o.get("company") or {}).get("display_name", "") or "Non communiqué",
        lieu=(o.get("location") or {}).get("display_name", ""),
        url=o.get("redirect_url", ""),
        description=nettoyer_html(o.get("description", "")),  # extrait (~500 caractères)
        date_publication=parser_date(o.get("created")),
        type_contrat=CONTRATS.get(o.get("contract_type", ""), ""),
        salaire_texte=salaire,
        salaire_min=smin,
        salaire_max=smax,
    )
