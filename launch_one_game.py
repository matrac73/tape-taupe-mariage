#!/usr/bin/env python3
"""Lance une partie (/api/start), choisit les coups pour atteindre le score voulu
(SCORE_CIBLE, ou la partie parfaite par defaut) et envoie le score (/api/scores).
Chaque execution est journalisee dans data/ (voir enregistrer).
Bibliotheque standard uniquement.

    python launch_one_game.py               # score = SCORE_CIBLE
    python launch_one_game.py --score 250   # vise 250 points
"""

import argparse
import json
import os
import random
import re
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

# ============================ PARAMETRES ============================
BASE_URL = "https://mariage.appelio.eu"
NOM = "Le coloc pa en folie"

SCORE_CIBLE = None  # score a atteindre ; None = partie parfaite (toutes les bonnes taupes)

TYPE_BONNE_TAUPE = 1  # 0 ou 1 : quel type il faut taper (a verifier en jeu)
POINTS_BONNE = 10  # points par bonne taupe tapee
POINTS_MAUVAISE = -15  # points par mauvaise taupe tapee (seulement si SCORE_CIBLE l'exige)

REACTION_MS = (180, 320)  # temps de reaction simule (min, max) apres apparition
MARGE_FIN_MS = 40  # on tape au plus tard (duree - marge) apres apparition

ATTENDRE_TEMPS_REEL = False  # attendre la vraie duree de la partie avant d'envoyer
DELAI_APRES_FIN_MS = 1500  # pause apres la derniere taupe
ENVOYER = False  # False = affiche seulement la requete, sans l'envoyer


# Noms des champs du POST /api/scores : A ADAPTER au vrai format
# (DevTools > Network > POST scores > Payload apres une vraie partie)
def construire_payload(partie_id, nom, score, coups):
    return {
        "id": partie_id,
        "name": nom,
        "score": score,
        "hits": coups,  # [[index_taupe, temps_ms], ...]
    }


# ====================================================================

RACINE = Path(__file__).resolve().parent
DOSSIER_DATA = RACINE / "data"
DOSSIER_DETAILS = DOSSIER_DATA / "runs"  # un JSON complet par execution
FICHIER_JOURNAL = DOSSIER_DATA / "runs.jsonl"  # une ligne resumee par execution
FICHIER_JS = DOSSIER_DATA / "runs.js"  # copie du journal lisible par dashboard.html ouvert en double-clic
_VERROU_JOURNAL = threading.Lock()

# Champs volumineux : presents dans le JSON detaille, absents du journal resume
CHAMPS_DETAIL = ("moles", "coups", "payload", "reponse_start", "reponse_score", "top")

HEADERS = {
    "Accept": "*/*",
    "Origin": BASE_URL,
    "Referer": BASE_URL + "/jeu/",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36"
    ),
}


def requete(methode, chemin, corps=None):
    data = None
    headers = dict(HEADERS)
    if corps is not None:
        data = json.dumps(corps, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    elif methode == "POST":
        data = b""
    req = urllib.request.Request(BASE_URL + chemin, data=data, headers=headers, method=methode)
    with urllib.request.urlopen(req, timeout=20) as rep:
        return json.loads(rep.read().decode("utf-8"))


def choisir_coups(moles, score_cible=None):
    """moles = [[apparition_ms, trou, type, duree_visible_ms], ...]

    Renvoie (coups, score). Sans cible : toutes les bonnes taupes. Avec une cible :
    la combinaison de bonnes (et si besoin de mauvaises) taupes dont le score est le
    plus proche de la cible, plafonnee au score parfait de la partie."""
    bonnes = [i for i, m in enumerate(moles) if m[2] == TYPE_BONNE_TAUPE]
    mauvaises = [i for i, m in enumerate(moles) if m[2] != TYPE_BONNE_TAUPE]
    nb_bonnes, nb_mauvaises = len(bonnes), 0
    if score_cible is not None:
        nb_bonnes, nb_mauvaises = min(
            ((b, m) for b in range(len(bonnes) + 1) for m in range(len(mauvaises) + 1)),
            key=lambda bm: (abs(bm[0] * POINTS_BONNE + bm[1] * POINTS_MAUVAISE - score_cible), bm[1]),
        )
    coups = []
    for i in sorted(random.sample(bonnes, nb_bonnes) + random.sample(mauvaises, nb_mauvaises)):
        t, _trou, _typ, duree = moles[i]
        reaction = min(random.randint(*REACTION_MS), max(1, duree - MARGE_FIN_MS))
        coups.append([i, t + reaction])
    return coups, nb_bonnes * POINTS_BONNE + nb_mauvaises * POINTS_MAUVAISE


def _decrire_erreur(etape, exc):
    erreur = {"etape": etape, "type": type(exc).__name__, "message": str(exc)}
    if isinstance(exc, urllib.error.HTTPError):
        erreur["http_status"] = exc.code
        try:
            erreur["corps"] = exc.read().decode("utf-8", errors="replace")[:2000]
        except Exception:
            pass
    return erreur


def enregistrer(run):
    """Ecrit data/runs/<run_id>.json (complet) et ajoute une ligne a data/runs.jsonl."""
    DOSSIER_DETAILS.mkdir(parents=True, exist_ok=True)
    (DOSSIER_DETAILS / f"{run['run_id']}.json").write_text(
        json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    resume = {k: v for k, v in run.items() if k not in CHAMPS_DETAIL}
    with _VERROU_JOURNAL:
        with FICHIER_JOURNAL.open("a", encoding="utf-8") as f:
            f.write(json.dumps(resume, ensure_ascii=False) + "\n")
        try:  # copie en .js : un fichier ouvert en file:// ne peut pas lire le .jsonl
            tmp = FICHIER_JS.with_suffix(".js.tmp")
            journal = FICHIER_JOURNAL.read_text(encoding="utf-8")
            tmp.write_text("window.__RUNS__(" + json.dumps(journal) + ");\n", encoding="utf-8")
            os.replace(tmp, FICHIER_JS)
        except OSError:
            pass  # fichier verrouille par le navigateur : la prochaine execution le rattrapera


def jouer(nom=NOM, envoyer=ENVOYER, score_cible=SCORE_CIBLE, lot_id=None, worker=None, verbeux=True):
    """Joue une partie complete, l'enregistre dans data/ et renvoie son compte rendu."""
    prefixe = f"[{worker:02d}] " if worker is not None else ""

    def log(*args):
        if verbeux:
            print(prefixe + " ".join(str(a) for a in args), flush=True)

    maintenant = datetime.now(timezone.utc)
    debut = time.monotonic()
    run = {
        "run_id": maintenant.strftime("%Y%m%dT%H%M%S%fZ") + (f"_w{worker:02d}" if worker is not None else ""),
        "lot_id": lot_id,
        "worker": worker,
        "date_utc": maintenant.isoformat(timespec="milliseconds"),
        "date_locale": maintenant.astimezone().isoformat(timespec="milliseconds"),
        "timestamp": maintenant.timestamp(),
        "nom": nom,
        "score_cible": score_cible,
        "statut": "erreur",
        "erreur": None,
        "base_url": BASE_URL,
        "parametres": {
            "type_bonne_taupe": TYPE_BONNE_TAUPE,
            "points_bonne": POINTS_BONNE,
            "points_mauvaise": POINTS_MAUVAISE,
            "reaction_ms": list(REACTION_MS),
            "marge_fin_ms": MARGE_FIN_MS,
            "attendre_temps_reel": ATTENDRE_TEMPS_REEL,
            "delai_apres_fin_ms": DELAI_APRES_FIN_MS,
            "envoyer": envoyer,
        },
    }
    etape = "start"
    try:
        t0 = time.monotonic()
        partie = requete("POST", "/api/start")
        run["latence_start_ms"] = round((time.monotonic() - t0) * 1000)
        moles = partie["moles"]
        coups, score = choisir_coups(moles, score_cible)
        bonnes = sum(1 for m in moles if m[2] == TYPE_BONNE_TAUPE)
        reactions = [t - moles[i][0] for i, t in coups]
        payload = construire_payload(partie["id"], nom, score, coups)
        run.update(
            partie_id=partie["id"],
            nb_taupes=len(moles),
            nb_bonnes=bonnes,
            nb_mauvaises=len(moles) - bonnes,
            nb_coups=len(coups),
            score=score,
            score_max=bonnes * POINTS_BONNE,
            duree_partie_ms=(moles[-1][0] + moles[-1][3]) if moles else 0,
            reaction_moy_ms=round(sum(reactions) / len(reactions), 1) if reactions else None,
            reaction_min_ms=min(reactions, default=None),
            reaction_max_ms=max(reactions, default=None),
            reponse_start=partie,
            moles=moles,
            coups=coups,
            payload=payload,
        )
        suffixe_id = re.sub(r"[^A-Za-z0-9_-]", "", str(partie["id"]))[:40]
        if suffixe_id:
            run["run_id"] += "_" + suffixe_id
        log(
            f"Partie {partie['id']} : {len(moles)} taupes, {bonnes} bonnes, score parfait = {bonnes * POINTS_BONNE}, "
            f"score vise = {'parfait' if score_cible is None else score_cible}, score joue = {score}"
        )
        if verbeux and worker is None:
            print("\nPOST", BASE_URL + "/api/scores")
            print(json.dumps(payload, ensure_ascii=False, indent=2))

        if not envoyer:
            run["statut"] = "non_envoye"
            log("Envoi desactive : requete non envoyee.")
        else:
            if ATTENDRE_TEMPS_REEL:
                etape = "attente"
                fin_ms = run["duree_partie_ms"] + DELAI_APRES_FIN_MS
                reste = fin_ms / 1000 - (time.monotonic() - debut)
                run["attente_s"] = round(max(reste, 0), 3)
                if reste > 0:
                    log(f"Attente de {reste:.1f} s (duree reelle de la partie)...")
                    time.sleep(reste)

            etape = "scores"
            t0 = time.monotonic()
            run["reponse_score"] = requete("POST", "/api/scores", payload)
            run["latence_score_ms"] = round((time.monotonic() - t0) * 1000)
            run["statut"] = "ok"
            log("Reponse :", run["reponse_score"])

            etape = "classement"
            top = requete("GET", "/api/scores")["top"]
            run["top"] = top[:10]
            run["rang"] = next(
                (r for r, e in enumerate(top, 1) if e.get("name") == nom and e.get("score") == score), None
            )
            run["meilleur_score_classement"] = top[0].get("score") if top else None
            if verbeux and worker is None:
                for rang, e in enumerate(top[:10], 1):
                    print(f"{rang:2d}. {e['name']} - {e['score']}")
    except Exception as exc:  # on journalise tout, meme les echecs
        run["erreur"] = _decrire_erreur(etape, exc)
        if etape == "classement":  # le score est bien parti, seul le classement a echoue
            run["statut"] = "ok"
        log(f"ERREUR ({etape}) : {type(exc).__name__}: {exc}")
    finally:
        run["duree_totale_s"] = round(time.monotonic() - debut, 3)
        enregistrer(run)
    return run


def main():
    p = argparse.ArgumentParser(description="Lance une partie et envoie le score.")
    p.add_argument("--score", type=int, default=SCORE_CIBLE, help="score a atteindre (defaut : partie parfaite)")
    p.add_argument("--nom", default=NOM, help="nom affiche au classement")
    p.add_argument("--sans-envoi", action="store_true", help="demarre la partie sans envoyer le score")
    args = p.parse_args()
    jouer(nom=args.nom, envoyer=ENVOYER and not args.sans_envoi, score_cible=args.score)


if __name__ == "__main__":
    main()
