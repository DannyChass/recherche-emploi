from . import adzuna, france_travail, jooble, remotive

SOURCES = {
    "france_travail": france_travail.rechercher,
    "adzuna": adzuna.rechercher,
    "jooble": jooble.rechercher,
    "remotive": remotive.rechercher,
}
