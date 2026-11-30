"""Génère un rapport HTML autonome (tri, filtres) et un export CSV."""
from __future__ import annotations

import csv
import html
import json
from datetime import datetime
from pathlib import Path

from .modele import Offre


def exporter_csv(offres: list[Offre], chemin: Path) -> None:
    with chemin.open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig : lisible par Excel
        w = csv.writer(f, delimiter=";")
        w.writerow(["Score", "Nouvelle", "Statut", "Titre", "Entreprise", "Lieu", "Contrat", "Salaire",
                    "Publiée le", "Source", "Compétences trouvées", "Lien", "Identifiant"])
        for o in offres:
            w.writerow([o.score, "oui" if o.nouvelle else "", o.statut, o.titre, o.entreprise, o.lieu,
                        o.type_contrat, o.salaire_texte,
                        o.date_publication.isoformat() if o.date_publication else "",
                        o.source, ", ".join(o.competences_trouvees), o.url, o.uid])


def generer_html(offres: list[Offre], chemin: Path, stats: dict) -> None:
    donnees = [{
        "uid": o.uid, "score": o.score, "nouvelle": o.nouvelle, "statut": o.statut,
        "titre": o.titre, "entreprise": o.entreprise, "lieu": o.lieu, "url": o.url,
        "contrat": o.type_contrat, "salaire": o.salaire_texte, "source": o.source,
        "date": o.date_publication.isoformat() if o.date_publication else "",
        "competences": o.competences_trouvees, "details": o.details_score,
        "extrait": o.description[:600],
    } for o in offres]
    json_donnees = json.dumps(donnees, ensure_ascii=False).replace("</", "<\\/")
    resume = " · ".join(f"{html.escape(k)} : {html.escape(str(v))}" for k, v in stats.items())
    chemin.write_text(GABARIT
                      .replace("__DATE__", datetime.now().strftime("%d/%m/%Y %H:%M"))
                      .replace("__RESUME__", resume)
                      .replace("__DONNEES__", json_donnees), encoding="utf-8")


GABARIT = r"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Offres d'emploi</title>
<style>
:root{--fond:#f6f7f9;--carte:#fff;--texte:#1c2330;--doux:#5d6778;--bord:#e2e5ea;--accent:#2f6fde;--ok:#1f9d55;--moyen:#d08a0b;--bas:#b0b7c3}
@media (prefers-color-scheme:dark){:root{--fond:#12161c;--carte:#1b2029;--texte:#e6e9ee;--doux:#98a2b3;--bord:#2b323d;--accent:#6c9cff;--ok:#3cc47c;--moyen:#e2a93b;--bas:#4a5260}}
*{box-sizing:border-box}
body{margin:0;background:var(--fond);color:var(--texte);font:15px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}
header{padding:20px 16px 8px;max-width:1100px;margin:auto}
h1{margin:0 0 4px;font-size:22px}
.meta{color:var(--doux);font-size:13px}
.barre{position:sticky;top:0;z-index:2;background:var(--fond);padding:10px 16px;max-width:1100px;margin:auto;display:flex;flex-wrap:wrap;gap:10px;align-items:center;border-bottom:1px solid var(--bord)}
.barre input[type=search]{flex:1 1 220px;padding:8px 10px;border:1px solid var(--bord);border-radius:8px;background:var(--carte);color:var(--texte)}
.barre label{font-size:13px;color:var(--doux);display:flex;gap:6px;align-items:center}
.barre select{padding:6px;border-radius:8px;border:1px solid var(--bord);background:var(--carte);color:var(--texte)}
main{max-width:1100px;margin:auto;padding:12px 16px 40px}
.offre{background:var(--carte);border:1px solid var(--bord);border-radius:10px;padding:14px 16px;margin-bottom:10px;display:grid;grid-template-columns:64px 1fr;gap:14px}
.score{font-size:22px;font-weight:700;text-align:center;border-radius:8px;padding:8px 0;color:#fff;height:fit-content}
.titre{font-weight:600;font-size:16px;color:var(--accent);text-decoration:none}
.titre:hover{text-decoration:underline}
.ligne{color:var(--doux);font-size:13px;margin-top:2px}
.puces{margin-top:8px;display:flex;flex-wrap:wrap;gap:6px}
.puce{font-size:12px;padding:2px 8px;border-radius:999px;border:1px solid var(--bord)}
.puce.comp{border-color:var(--ok);color:var(--ok)}
.badge{font-size:11px;font-weight:700;padding:2px 7px;border-radius:4px;background:var(--accent);color:#fff;margin-left:6px;vertical-align:2px}
.badge.statut{background:var(--doux)}
details{margin-top:8px;font-size:13px;color:var(--doux)}
details p{white-space:pre-wrap;margin:6px 0}
code{font-size:12px;user-select:all}
.vide{text-align:center;color:var(--doux);padding:40px}
@media (max-width:560px){.offre{grid-template-columns:1fr}.score{width:64px}}
</style></head><body>
<header><h1>Offres d'emploi triées</h1><div class="meta">Généré le __DATE__ · __RESUME__</div></header>
<div class="barre">
  <input type="search" id="q" placeholder="Filtrer (titre, entreprise, lieu, compétence…)">
  <label>Score min <input type="range" id="min" min="0" max="100" value="0"><span id="minv">0</span></label>
  <label><input type="checkbox" id="nouv"> Nouvelles seulement</label>
  <label>Trier <select id="tri"><option value="score">par score</option><option value="date">par date</option></select></label>
</div>
<main id="liste"></main>
<script>
const OFFRES = __DONNEES__;
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const couleur = s => s >= 70 ? "var(--ok)" : s >= 45 ? "var(--moyen)" : "var(--bas)";
const lienSur = u => /^https?:\/\//i.test(u) ? u : "#";
function rendre(){
  const q = $("q").value.toLowerCase(), min = +$("min").value, nouv = $("nouv").checked, tri = $("tri").value;
  $("minv").textContent = min;
  let l = OFFRES.filter(o => o.score >= min && (!nouv || o.nouvelle) &&
    (!q || [o.titre,o.entreprise,o.lieu,o.source,o.competences.join(" ")].join(" ").toLowerCase().includes(q)));
  l.sort(tri === "date" ? (a,b) => b.date.localeCompare(a.date) : (a,b) => b.score - a.score);
  $("liste").innerHTML = l.length ? l.map(o => `
   <article class="offre">
    <div class="score" style="background:${couleur(o.score)}">${o.score}</div>
    <div>
     <a class="titre" href="${esc(lienSur(o.url))}" target="_blank" rel="noopener">${esc(o.titre)}</a>
     ${o.nouvelle ? '<span class="badge">NOUVELLE</span>' : ""}
     ${o.statut && !["nouvelle","vue"].includes(o.statut) ? `<span class="badge statut">${esc(o.statut)}</span>` : ""}
     <div class="ligne">${esc(o.entreprise)} · ${esc(o.lieu)}${o.contrat ? " · " + esc(o.contrat) : ""}${o.salaire ? " · " + esc(o.salaire) : ""}</div>
     <div class="ligne">${esc(o.source)}${o.date ? " · publiée le " + esc(o.date.split("-").reverse().join("/")) : ""}</div>
     <div class="puces">${o.competences.map(c => `<span class="puce comp">${esc(c)}</span>`).join("")}</div>
     <details><summary>Détail du score et extrait</summary>
      <div>${Object.entries(o.details).map(([k,v]) => `${esc(k)} : ${esc(v)}`).join(" · ")}</div>
      <p>${esc(o.extrait)}…</p>
      <div>Identifiant (pour suivre la candidature) : <code>${esc(o.uid)}</code></div>
     </details>
    </div>
   </article>`).join("") : '<div class="vide">Aucune offre ne correspond aux filtres.</div>';
}
["q","min","nouv","tri"].forEach(id => $(id).addEventListener("input", rendre));
rendre();
</script></body></html>"""
