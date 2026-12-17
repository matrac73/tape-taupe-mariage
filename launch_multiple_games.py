#!/usr/bin/env python3
"""Lance plusieurs parties a intervalle regulier : MAX_PARTIES par PERIODE_S au maximum
(40 par 10 min, soit une toutes les 15 s). Chaque partie est journalisee dans data/.

Exemples :
    python launch_multiple_games.py                 # 10000 parties, une toutes les 15 s
    python launch_multiple_games.py -n 20 -s 4      # 20 parties, 4 simultanees au maximum
    python launch_multiple_games.py -n 3 --numeroter --sans-envoi
    python launch_multiple_games.py -n 10 --score 250   # chaque partie vise 250 points
"""

import argparse
import json
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import launch_one_game as jeu

MAX_PARTIES = 40  # nombre maximal de lancements...
PERIODE_S = 600  # ...sur toute periode glissante de cette duree (secondes)
MARGE_S = 2  # marge sur la periode, pour absorber les variations de latence


class Cadenceur:
    """Espace regulierement les lancements, sans jamais depasser MAX_PARTIES par PERIODE_S.

    Un retard n'est jamais rattrape par une rafale. Les lancements deja presents dans le
    journal comptent aussi : relancer le script ne remet pas le quota a zero."""

    def __init__(self):
        self.fenetre = PERIODE_S + MARGE_S
        self.intervalle = self.fenetre / MAX_PARTIES
        self.departs = deque(self._departs_recents(), maxlen=MAX_PARTIES)

    def _departs_recents(self):
        if not jeu.FICHIER_JOURNAL.exists():
            return []
        limite, departs = time.time() - self.fenetre, []
        with jeu.FICHIER_JOURNAL.open(encoding="utf-8") as f:
            for ligne in f:
                try:
                    t = json.loads(ligne)["timestamp"]
                except (ValueError, KeyError):
                    continue
                if t > limite:
                    departs.append(t)
        return sorted(departs)

    def delai(self):
        """Secondes a attendre avant le prochain lancement autorise."""
        if not self.departs:
            return 0
        prochain = self.departs[-1] + self.intervalle
        if len(self.departs) == MAX_PARTIES:
            prochain = max(prochain, self.departs[0] + self.fenetre)
        return max(0, prochain - time.time())

    def attendre(self):
        while (reste := self.delai()) > 0:
            time.sleep(reste)
        self.departs.append(time.time())


def main():
    p = argparse.ArgumentParser(description="Lance plusieurs parties en parallele.")
    p.add_argument("-n", "--nombre", type=int, default=10000, help="nombre total de parties (defaut : 10000)")
    p.add_argument("-s", "--simultanees", type=int, default=40, help="parties en meme temps au maximum (defaut : 40)")
    p.add_argument(
        "--score", type=int, default=jeu.SCORE_CIBLE, help="score a atteindre par partie (defaut : partie parfaite)"
    )
    p.add_argument("--nom", default=jeu.NOM, help="nom affiche au classement")
    p.add_argument("--numeroter", action="store_true", help="ajoute un numero au nom (Nom 1, Nom 2, ...)")
    p.add_argument("--sans-envoi", action="store_true", help="demarre les parties sans envoyer les scores")
    args = p.parse_args()

    simultanees = max(1, min(args.simultanees or args.nombre, args.nombre))
    lot_id = datetime.now().strftime("lot_%Y%m%d_%H%M%S")
    print(f"{lot_id} : {args.nombre} parties, {simultanees} simultanees au maximum")
    cadenceur = Cadenceur()
    print(
        f"Cadence : une partie toutes les {cadenceur.intervalle:.1f} s "
        f"({MAX_PARTIES} par {PERIODE_S / 60:g} min au maximum), Ctrl+C pour arreter"
    )
    if (reste := cadenceur.delai()) > 0:
        print(f"Lancements recents dans le journal : premier depart dans {reste:.0f} s")
    print()
    places = threading.Semaphore(simultanees)

    def lancer(i):
        try:
            nom = f"{args.nom} {i + 1}" if args.numeroter else args.nom
            return jeu.jouer(
                nom=nom,
                envoyer=jeu.ENVOYER and not args.sans_envoi,
                score_cible=args.score,
                lot_id=lot_id,
                worker=i + 1,
            )
        finally:
            places.release()

    debut = time.monotonic()
    with ThreadPoolExecutor(max_workers=simultanees) as pool:
        futurs = []
        try:
            for i in range(args.nombre):
                places.acquire()  # attend une place libre avant de prendre un creneau
                cadenceur.attendre()
                futurs.append(pool.submit(lancer, i))
        except KeyboardInterrupt:
            print("\nArret demande : fin des parties en cours...")
    runs = [f.result() for f in futurs]

    print(f"\n{'#':>3}  {'statut':<11} {'score':>6} {'rang':>5} {'duree':>8}  nom")
    for r in runs:
        print(
            f"{r['worker']:>3}  {r['statut']:<11} {str(r.get('score', '-')):>6} "
            f"{str(r.get('rang') or '-'):>5} {r['duree_totale_s']:>7.1f}s  {r['nom']}"
        )
    ok = sum(1 for r in runs if r["statut"] == "ok")
    print(f"\n{ok}/{len(runs)} scores envoyes en {time.monotonic() - debut:.1f} s. Details dans data/.")


if __name__ == "__main__":
    main()
