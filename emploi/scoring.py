"""Note chaque offre de 0 à 100 selon le profil.

Répartition des points :
  - compétences (pondérées)          60 pts
  - intitulé visé dans le titre      20 pts
  - fraîcheur de l'offre             10 pts
  - contrat préféré                   5 pts
  - télétravail mentionné             5 pts  (si accepté dans le profil)
"""
from __future__ import annotations

import re
from datetime import date

from .modele import Offre
from .outils import contient, normaliser

MOTS_TELETRAVAIL = ["teletravail", "remote", "hybride", "full remote", "travail a distance"]

# « 3 ans d'expérience », « 3 à 5 ans d’expérience », « 5+ ans d'exp », « 4+ years of experience »
_EXPERIENCE = re.compile(
    r"(\d{1,2})\s*\+?\s*(?:(?:a|-|/)\s*\d{1,2}\s*)?(?:ans?\s+(?:d\s*['’]\s*|de\s+)?(?:experience|exp)"
    r"|years?\s+(?:of\s+)?(?:experience|exp))")


def experience_exigee(texte_normalise: str) -> int | None:
    """Nombre minimal d'années d'expérience demandé dans l'offre, s'il est indiqué."""
    valeurs = [int(m.group(1)) for m in _EXPERIENCE.finditer(texte_normalise)]
    valeurs = [v for v in valeurs if v <= 20]
    return min(valeurs) if valeurs else None


def exclue(offre: Offre, profil: dict) -> str | None:
    """Renvoie la raison de l'exclusion, ou None si l'offre est gardée."""
    f = profil.get("filtres", {})
    titre = normaliser(offre.titre)
    for mot in f.get("mots_exclus_titre", []):
        if contient(titre, mot):
            return f"titre contient « {mot} »"
    desc = normaliser(offre.description)
    for mot in f.get("mots_exclus_description", []):
        if contient(desc, mot):
            return f"description contient « {mot} »"
    smin = f.get("salaire_minimum_annuel", 0)
    if smin and offre.salaire_max and offre.salaire_max < smin:
        return "salaire trop bas"
    return None


def noter(offre: Offre, profil: dict) -> None:
    titre = normaliser(offre.titre)
    texte = f"{titre} {normaliser(offre.description)}"
    details: dict[str, float] = {}

    # Compétences
    competences = profil.get("competences", [])
    # Une offre ne cite jamais tout un profil large : le maximum est atteint dès
    # « poids_competences_pour_max » points de poids trouvés (25 par défaut).
    plafond = profil.get("filtres", {}).get("poids_competences_pour_max", 25)
    total = min(sum(c.get("poids", 1) for c in competences), plafond) or 1
    obtenu = 0
    trouvees = []
    for c in competences:
        termes = [c["nom"], *c.get("synonymes", [])]
        if any(contient(texte, t) for t in termes):
            obtenu += c.get("poids", 1)
            trouvees.append(c["nom"])
    details["compétences"] = round(60 * min(obtenu, total) / total, 1)

    # Intitulé visé
    cibles = profil.get("titres", {}).get("cibles", [])
    details["titre"] = 20 if any(contient(titre, t) for t in cibles) else 0

    # Fraîcheur
    if offre.date_publication:
        age = (date.today() - offre.date_publication).days
        details["fraîcheur"] = 10 if age <= 2 else 7 if age <= 7 else 4 if age <= 14 else 0
    else:
        details["fraîcheur"] = 3

    # Contrat
    preferes = [normaliser(x) for x in profil.get("filtres", {}).get("types_contrat_preferes", [])]
    details["contrat"] = 5 if normaliser(offre.type_contrat) in preferes else 0

    # Télétravail
    teletravail = profil.get("recherche", {}).get("teletravail_accepte", False)
    details["télétravail"] = 5 if teletravail and any(contient(texte, m) for m in MOTS_TELETRAVAIL) else 0

    # Expérience exigée trop élevée
    exp_max = profil.get("filtres", {}).get("experience_max_annees")
    exigee = experience_exigee(texte)
    if exp_max is not None and exigee is not None and exigee > exp_max:
        details["expérience"] = -15

    offre.details_score = details
    offre.competences_trouvees = trouvees
    offre.score = max(0, min(100, round(sum(details.values()))))


def dedoublonner(offres: list[Offre]) -> list[Offre]:
    """La même offre publiée sur plusieurs sites : on garde la version la plus détaillée."""
    meilleures: dict[tuple, Offre] = {}
    for o in offres:
        cle = (normaliser(o.titre), normaliser(o.entreprise))
        if cle not in meilleures or len(o.description) > len(meilleures[cle].description):
            meilleures[cle] = o
    return list(meilleures.values())
