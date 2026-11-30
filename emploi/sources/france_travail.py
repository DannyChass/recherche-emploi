"""API officielle France Travail — Offres d'emploi v2.
Inscription gratuite : https://francetravail.io/ (créer une application, abonner « Offres d'emploi v2 »)."""
from __future__ import annotations

import os
import time

from ..modele import Offre
from ..outils import ErreurAPI, extraire_salaire_annuel, parser_date, requete

URL_TOKEN = "https://entreprise.francetravail.fr/connexion/oauth2/access_token"
URL_RECHERCHE = "https://api.francetravail.io/partenaire/offresdemploi/v2/offres/search"
PAR_PAGE = 150          # maximum autorisé par l'API
PAGES_MAX = 2
FENETRES_AUTORISEES = (1, 3, 7, 14, 31)


def _jeton() -> str:
    cid = os.environ.get("FRANCE_TRAVAIL_CLIENT_ID")
    secret = os.environ.get("FRANCE_TRAVAIL_CLIENT_SECRET")
    if not cid or not secret:
        raise ErreurAPI("FRANCE_TRAVAIL_CLIENT_ID / _SECRET absents du fichier .env")
    rep = requete(URL_TOKEN, methode="POST", params={"realm": "/partenaire"}, corps_form={
        "grant_type": "client_credentials",
        "client_id": cid,
        "client_secret": secret,
        "scope": "api_offresdemploiv2 o2dsoffre",
    })
    return rep["access_token"]


def rechercher(profil: dict) -> list[Offre]:
    r = profil["recherche"]
    jeton = _jeton()
    jours = next((j for j in FENETRES_AUTORISEES if j >= r.get("publiees_depuis_jours", 14)), 31)
    offres: list[Offre] = []
    for mot in r["mots_cles"]:
        for page in range(PAGES_MAX):
            debut = page * PAR_PAGE
            rep = requete(URL_RECHERCHE, headers={"Authorization": f"Bearer {jeton}"}, params={
                # L'API attend des mots séparés par des virgules (tous doivent être présents)
                "motsCles": ",".join(mot.split()),
                "departement": r.get("departement") or None,
                "publieeDepuis": jours,
                "range": f"{debut}-{debut + PAR_PAGE - 1}",
                "sort": 1,
            })
            resultats = (rep or {}).get("resultats", [])
            offres.extend(_convertir(o) for o in resultats)
            time.sleep(0.4)  # limite de débit de l'API
            if len(resultats) < PAR_PAGE:
                break
    return offres


def _convertir(o: dict) -> Offre:
    salaire = (o.get("salaire") or {}).get("libelle", "")
    smin, smax = extraire_salaire_annuel(salaire)
    url = (o.get("origineOffre") or {}).get("urlOrigine") or \
        f"https://candidat.francetravail.fr/offres/recherche/detail/{o['id']}"
    return Offre(
        source="France Travail",
        id_source=str(o["id"]),
        titre=o.get("intitule", ""),
        entreprise=(o.get("entreprise") or {}).get("nom", "") or "Non communiqué",
        lieu=(o.get("lieuTravail") or {}).get("libelle", ""),
        url=url,
        description=o.get("description", ""),
        date_publication=parser_date(o.get("dateCreation")),
        type_contrat=o.get("typeContrat", ""),
        salaire_texte=salaire,
        salaire_min=smin,
        salaire_max=smax,
    )
