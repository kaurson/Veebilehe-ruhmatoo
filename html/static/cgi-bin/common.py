# Ühised abifunktsioonid CGI-skriptidele (ainult Pythoni standardteek, raamistikke ei kasutata).
# Autor: Kaur Ilison
import json
import sqlite3
import sys
from pathlib import Path

# Andmebaas asub projekti juurkaustas: <projekt>/rss_database.db
DB_PATH = Path(__file__).resolve().parents[3] / "rss_database.db"


def send_json(data, status="200 OK"):
    """Prindib CGI vastuse: HTTP-päised ja JSON-keha."""
    body = json.dumps(data, ensure_ascii=False)
    sys.stdout.buffer.write(
        f"Status: {status}\r\nContent-Type: application/json; charset=utf-8\r\n"
        f"Cache-Control: no-store\r\n\r\n".encode("utf-8")
    )
    sys.stdout.buffer.write(body.encode("utf-8"))


def get_articles(limit, offset):
    """Tagastab uusimad artiklid (uuemad id-d enne), alates offset-ist."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT id, title, published, source, link FROM articles "
            "ORDER BY id DESC LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
    finally:
        conn.close()
    return [dict(row) for row in rows]


def int_param(form, name, default, low, high):
    """Loeb päringust täisarvu ja hoiab selle lubatud vahemikus."""
    try:
        value = int(form.get(name, [default])[0])
    except ValueError:
        return default
    return max(low, min(high, value))
