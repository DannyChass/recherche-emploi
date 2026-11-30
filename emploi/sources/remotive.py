"""API publique Remotive — offres en télétravail complet, sans clé.
Remotive demande de ne pas l'interroger plus de quelques fois par jour."""
from __future__ import annotations

from datetime import date, timedelta

from ..modele import Offre
from ..outils import nettoyer_html, parser_date, requete

URL = "https://remotive.com/api/remote-jobs"


def rechercher(profil: dict) -> list[Offre]:
    r = profil["recherche"]
    limite = date.today() - timedelta(days=r.get("publiees_depuis_jours", 14))
    offres: list[Offre] = []
    for mot in r["mots_cles"]:
        rep = requete(URL, params={"search": mot, "limit": 100})
        for o in (rep or {}).get("jobs", []):
            offre = _convertir(o)
            if offre.date_publication is None or offre.date_publication >= limite:
                offres.append(offre)
    return offres


def _convertir(o: dict) -> Offre:
    return Offre(
        source="Remotive",
        id_source=str(o["id"]),
        titre=o.get("title", ""),
        entreprise=o.get("company_name", "") or "Non communiqué",
        lieu=f"Télétravail ({o.get('candidate_required_location', '')})",
        url=o.get("url", ""),
        description=nettoyer_html(o.get("description", "")) + " télétravail remote",
        date_publication=parser_date(o.get("publication_date")),
        type_contrat={"full_time": "CDI", "contract": "Freelance"}.get(o.get("job_type", ""), o.get("job_type", "")),
        salaire_texte=o.get("salary", ""),
    )
