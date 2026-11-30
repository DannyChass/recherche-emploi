# Recherche d'emploi automatisée

Interroge plusieurs API d'offres d'emploi, supprime les doublons, note chaque offre de 0 à 100
selon votre profil, puis génère un rapport HTML triable et un export CSV (ouvrable dans Excel).

Python 3.11 ou plus récent, **aucune dépendance à installer**.

## Sources

| Source | Couverture | Clé |
|---|---|---|
| France Travail | API officielle, offres France Travail et partenaires | gratuite, sur [francetravail.io](https://francetravail.io/) |
| Adzuna | agrège des milliers de job boards | gratuite, sur [developer.adzuna.com](https://developer.adzuna.com/) |
| Jooble | agrégateur | gratuite sur demande, sur [jooble.org/api/about](https://jooble.org/api/about) |
| Remotive | 100 % télétravail, souvent en anglais | aucune |

**Indeed et LinkedIn** ne proposent pas d'API de recherche d'offres aux particuliers, et leurs
conditions d'utilisation interdisent le scraping. Leurs offres remontent tout de même en partie
via Adzuna et Jooble. Pour LinkedIn, le plus efficace reste une alerte e-mail sur le site.

## Installation

1. Copiez `.env.example` en `.env` et renseignez les clés des sources que vous voulez utiliser.
   - **France Travail** : créez un compte sur francetravail.io, puis une application, et abonnez-la
     à l'API « Offres d'emploi v2 ». Copiez l'identifiant client et la clé secrète.
   - **Adzuna** : inscrivez-vous, puis copiez l'`app_id` et l'`app_key`.
2. Remplissez **`profil.toml`** : mots-clés, lieu, intitulés visés, compétences et leurs poids.
3. Activez les sources voulues dans la section `[sources]` de `profil.toml`.

## Utilisation

```
python recherche.py                         # recherche, puis ouvre le rapport
python recherche.py --sources adzuna        # une seule source
python recherche.py statut "Adzuna:123" postulé
python recherche.py suivi                   # historique des offres
python recherche.py suivi postulé           # candidatures envoyées
```

Les rapports sont écrits dans `rapports/`, et l'historique dans `data/historique.db`.
Une offre passée au statut `ignorée` n'apparaît plus dans les rapports suivants.

## Calcul du score (sur 100)

| Critère | Points |
|---|---|
| Compétences trouvées (pondérées ; maximum atteint à `poids_competences_pour_max` points de poids) | 60 |
| Un intitulé visé figure dans le titre | 20 |
| Fraîcheur (2 j : 10, 7 j : 7, 14 j : 4) | 10 |
| Type de contrat préféré | 5 |
| Télétravail mentionné (si accepté) | 5 |

Une offre qui exige plus de `experience_max_annees` années d'expérience perd 15 points.
Les offres dont le titre contient un mot exclu (stage, alternance, senior…) sont écartées.

Adzuna et Jooble ne renvoient qu'un extrait de l'annonce. Le score de compétences y est donc
plus bas que pour France Travail, qui fournit le texte complet.
