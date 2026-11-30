"""Utilitaires partagés : HTTP (stdlib uniquement), texte, dates, .env."""
from __future__ import annotations

import html
import json
import os
import re
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime
from pathlib import Path

USER_AGENT = "RechercheEmploi/1.0 (outil personnel)"


class ErreurAPI(Exception):
    pass


def requete(url: str, *, params: dict | None = None, methode: str = "GET",
            headers: dict | None = None, corps_json: dict | None = None,
            corps_form: dict | None = None, timeout: int = 30):
    """Envoie une requête HTTP et renvoie le JSON décodé (None si 204)."""
    if params:
        params = {k: v for k, v in params.items() if v not in (None, "")}
        url = f"{url}{'&' if '?' in url else '?'}{urllib.parse.urlencode(params)}"
    h = {"User-Agent": USER_AGENT, "Accept": "application/json", **(headers or {})}
    data = None
    if corps_json is not None:
        data = json.dumps(corps_json).encode()
        h["Content-Type"] = "application/json"
    elif corps_form is not None:
        data = urllib.parse.urlencode(corps_form).encode()
        h["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=data, headers=h, method=methode)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if r.status == 204:
                return None
            brut = r.read()
            return json.loads(brut) if brut else None
    except urllib.error.HTTPError as e:
        detail = e.read()[:300].decode(errors="replace")
        raise ErreurAPI(f"HTTP {e.code} sur {url.split('?')[0]} : {detail}") from None
    except urllib.error.URLError as e:
        raise ErreurAPI(f"Connexion impossible à {url.split('?')[0]} : {e.reason}") from None


def charger_env(chemin: Path) -> None:
    """Charge un fichier .env simple (CLE=valeur) dans os.environ."""
    if not chemin.exists():
        return
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#") or "=" not in ligne:
            continue
        cle, val = ligne.split("=", 1)
        os.environ.setdefault(cle.strip(), val.strip().strip('"').strip("'"))


def normaliser(texte: str) -> str:
    """Minuscules, sans accents, espaces compactés — pour comparer du texte."""
    texte = unicodedata.normalize("NFKD", texte or "")
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", texte.lower()).strip()


def contient(texte_normalise: str, terme: str) -> bool:
    """Le terme apparaît-il comme mot entier ? Gère c++, c#, .net, node.js…"""
    t = normaliser(terme)
    if not t:
        return False
    motif = r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])"
    return re.search(motif, texte_normalise) is not None


def nettoyer_html(texte: str) -> str:
    texte = re.sub(r"<(br|/p|/li|/div)[^>]*>", "\n", texte or "", flags=re.I)
    texte = re.sub(r"<[^>]+>", " ", texte)
    return re.sub(r"[ \t]+", " ", html.unescape(texte)).strip()


def parser_date(valeur) -> date | None:
    if not valeur:
        return None
    s = str(valeur).strip().replace("Z", "+00:00")
    s = re.sub(r"(\.\d{6})\d+", r"\1", s)  # fractions de seconde trop longues
    try:
        return datetime.fromisoformat(s).date()
    except ValueError:
        try:
            return date.fromisoformat(s[:10])
        except ValueError:
            return None


def extraire_salaire_annuel(texte: str) -> tuple[float | None, float | None]:
    """Extrait (min, max) annuels d'un libellé du type 'Annuel de 35000 Euros à 42000 Euros'
    ou 'Mensuel de 2500.0 Euros'. Renvoie (None, None) si rien d'exploitable."""
    if not texte:
        return None, None
    t = normaliser(texte)
    nombres = [float(n.replace(" ", "").replace(",", ".")) for n in
               re.findall(r"\d[\d ]*(?:[.,]\d+)?", t)]
    horaire = "horaire" in t or "heure" in t
    nombres = [n for n in nombres if n >= (5 if horaire else 100)]
    if not nombres:
        return None, None
    mult = 1
    if horaire:
        mult = 1607  # durée légale annuelle
    elif "mensuel" in t or "mois" in t:
        mult = 12
    elif max(nombres) < 1000:  # « 45k »
        mult = 1000 if "k" in t else 1
    return min(nombres) * mult, max(nombres) * mult
