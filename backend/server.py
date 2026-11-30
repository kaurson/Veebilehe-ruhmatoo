# Veebiserver ainult Pythoni standardteegiga (http.server), ilma raamistiketa.
# Serveerib lehed kaustast html/static ja JSON-andmed brauserile.
# Käivitamine: cd backend && python server.py [port]   (vaikimisi port 8000)
# Autor: Kaur Ilison
import json
import re
import sqlite3
import sys
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlparse

from inference import classify

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "rss_database.db"
STATIC_DIR = ROOT / "html" / "static"
SCAN_LIMIT = 40  # mitu viimast artiklit kategoriseerimiseks läbi vaadatakse

# Mudelit kasutab korraga ainult üks päring (mudel laaditakse esimesel kasutamisel).
model_lock = Lock()


def query(sql, params=()):
    """Käivitab SELECT-päringu ja tagastab read sõnastikena."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def get_articles(limit, offset):
    """Uusimad artiklid enne, alates offset-ist."""
    return query(
        "SELECT id, title, published, source, link FROM articles "
        "ORDER BY id DESC LIMIT ? OFFSET ?",
        (limit, offset),
    )


def get_article(article_id):
    """Üks artikkel id järgi või None."""
    rows = query(
        "SELECT id, source, title, published, link, summary FROM articles WHERE id = ?",
        (article_id,),
    )
    return rows[0] if rows else None


def categorised_feed(categories, limit):
    """Artiklid, mille mudeli valitud kategooria kuulub kasutaja valikusse."""
    selected = [c.strip() for c in categories.split(",") if c.strip()]
    if len(selected) < 2:
        raise ValueError("Lisa vähemalt 2 kategooriat")

    matches = []
    for article in get_articles(SCAN_LIMIT, 0):
        with model_lock:
            result = classify(title=article["title"], categories=",".join(selected))
        if result["choice"] in selected:
            matches.append({**article, "category": result["choice"],
                            "confidence": result["confidence"]})
    matches.sort(key=lambda a: a["confidence"] or 0, reverse=True)
    return matches[:limit]


def to_int(values, default):
    """Esimene päringuväärtus täisarvuna või vaikeväärtus."""
    try:
        return max(0, int(values[0]))
    except (TypeError, ValueError, IndexError):
        return default


class Handler(SimpleHTTPRequestHandler):
    """Vastab API-päringutele JSON-iga, kõik muu on staatiline fail."""

    def end_headers(self):
        # Vahemälu välja, et muudatused oleksid kohe näha; CORS lubab lehel serverit
        # teiselt aadressilt (nt kodu.ut.ee) kutsuda.
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()

    def send_json(self, data, status=HTTPStatus.OK):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        params = parse_qs(url.query)
        try:
            # /articles/{limit}/{offset}
            m = re.fullmatch(r"/articles/(\d+)/(\d+)", url.path)
            if m:
                limit = min(int(m[1]), 50)
                return self.send_json(get_articles(limit, int(m[2])))
            # /articles/{id}
            m = re.fullmatch(r"/articles/(\d+)", url.path)
            if m:
                article = get_article(int(m[1]))
                if article is None:
                    return self.send_json({"detail": "Artiklit ei leitud"}, HTTPStatus.NOT_FOUND)
                return self.send_json(article)
            # /classify?title=...&summary=...
            if url.path == "/classify":
                title = params.get("title", [None])[0]
                summary = params.get("summary", [None])[0]
                with model_lock:
                    return self.send_json(classify(title, summary))
            # /categorised-feed?categories=a,b&limit=5
            if url.path == "/categorised-feed":
                categories = params.get("categories", [""])[0]
                return self.send_json(categorised_feed(categories, min(to_int(params.get("limit"), 5), 50)))
        except ValueError as error:
            return self.send_json({"detail": str(error)}, HTTPStatus.BAD_REQUEST)
        except Exception as error:
            return self.send_json({"detail": str(error)}, HTTPStatus.INTERNAL_SERVER_ERROR)
        super().do_GET()  # staatilised failid


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    handler = partial(Handler, directory=str(STATIC_DIR))
    print(f"Server töötab: http://0.0.0.0:{port}")
    ThreadingHTTPServer(("0.0.0.0", port), handler).serve_forever()
