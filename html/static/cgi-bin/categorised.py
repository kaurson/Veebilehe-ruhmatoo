#!/usr/bin/env python3
# CGI-skript: tagastab artiklid, mille kategooria (mudeli järgi) on kasutaja valikus.
# Kasutus: cgi-bin/categorised.py?categories=business,sports&limit=5
# Autor: Kaur Ilison
import os
import sys
from pathlib import Path
from urllib.parse import parse_qs

from common import get_articles, int_param, send_json

SCAN_LIMIT = 50  # mitu viimast artiklit kategoriseerimiseks läbi vaadatakse

form = parse_qs(os.environ.get("QUERY_STRING", ""))
names = [c.strip() for c in form.get("categories", [""])[0].split(",") if c.strip()]
limit = int_param(form, "limit", 5, 1, 50)

if len(names) < 2:
    send_json({"error": "Lisa vähemalt 2 kategooriat"}, "400 Bad Request")
    sys.exit(0)

try:
    # Mudel (backend/inference.py) laetakse alles siin, et teised skriptid oleksid kiired.
    backend = Path(__file__).resolve().parents[3] / "backend"
    sys.path.insert(0, str(backend))
    os.chdir(backend)  # inference.py otsib mudelikausta "Julia-1" jooksvast kaustast
    from inference import classify

    matches = []
    for article in get_articles(SCAN_LIMIT, 0):
        result = classify(article["title"], None, names)
        if result["choice"] in names:
            matches.append(article)
            if len(matches) >= limit:
                break
    send_json(matches)
except Exception as error:
    # Nt kui mudel või selle teegid pole serveris saadaval.
    send_json({"error": f"Kategoriseerimine ebaõnnestus: {error}"}, "503 Service Unavailable")
