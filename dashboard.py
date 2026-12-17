#!/usr/bin/env python3
"""Sert le dashboard (index.html + data/) en local et l'ouvre dans le navigateur.

    python dashboard.py [port]
"""

import sys
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RACINE = Path(__file__).resolve().parent


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")  # donnees toujours fraiches
        super().end_headers()

    def log_message(self, *args):
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    serveur = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(RACINE)))
    url = f"http://127.0.0.1:{port}/"
    print(f"Dashboard sur {url} (Ctrl+C pour arreter)")
    webbrowser.open(url)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
