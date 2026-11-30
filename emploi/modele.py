from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


@dataclass
class Offre:
    source: str
    id_source: str
    titre: str
    entreprise: str
    lieu: str
    url: str
    description: str = ""
    date_publication: date | None = None
    type_contrat: str = ""
    salaire_texte: str = ""
    salaire_min: float | None = None
    salaire_max: float | None = None
    # Rempli par le scoring
    score: int = 0
    competences_trouvees: list[str] = field(default_factory=list)
    details_score: dict = field(default_factory=dict)
    nouvelle: bool = True
    statut: str = "nouvelle"

    @property
    def uid(self) -> str:
        return f"{self.source}:{self.id_source}"
