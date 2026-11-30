"""Historique SQLite : permet de signaler les offres nouvelles et de suivre vos candidatures."""
from __future__ import annotations

import sqlite3
from datetime import date
from pathlib import Path

from .modele import Offre

STATUTS = ("nouvelle", "vue", "postulé", "entretien", "refus", "ignorée")


class Historique:
    def __init__(self, chemin: Path):
        chemin.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(chemin)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS offres (
                uid TEXT PRIMARY KEY,
                source TEXT, titre TEXT, entreprise TEXT, lieu TEXT, url TEXT,
                score INTEGER, date_publication TEXT,
                premiere_vue TEXT, derniere_vue TEXT,
                statut TEXT DEFAULT 'nouvelle'
            )""")

    def enregistrer(self, offres: list[Offre]) -> None:
        """Renseigne offre.nouvelle / offre.statut et met à jour l'historique."""
        aujourdhui = date.today().isoformat()
        for o in offres:
            ligne = self.db.execute("SELECT statut, premiere_vue FROM offres WHERE uid=?", (o.uid,)).fetchone()
            o.nouvelle = ligne is None or ligne[1] == aujourdhui
            o.statut = ligne[0] if ligne else "nouvelle"
            self.db.execute("""
                INSERT INTO offres (uid, source, titre, entreprise, lieu, url, score, date_publication,
                                    premiere_vue, derniere_vue)
                VALUES (?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(uid) DO UPDATE SET score=excluded.score, derniere_vue=excluded.derniere_vue
            """, (o.uid, o.source, o.titre, o.entreprise, o.lieu, o.url, o.score,
                  o.date_publication.isoformat() if o.date_publication else None, aujourdhui, aujourdhui))
        self.db.commit()

    def changer_statut(self, uid: str, statut: str) -> bool:
        cur = self.db.execute("UPDATE offres SET statut=? WHERE uid=?", (statut, uid))
        self.db.commit()
        return cur.rowcount > 0

    def lister(self, statut: str | None = None):
        sql = "SELECT uid, statut, score, titre, entreprise, url FROM offres"
        args: tuple = ()
        if statut:
            sql += " WHERE statut=?"
            args = (statut,)
        return self.db.execute(sql + " ORDER BY score DESC", args).fetchall()
