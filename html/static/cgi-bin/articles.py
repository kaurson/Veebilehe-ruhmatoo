#!/usr/bin/env python3
# CGI-skript: tagastab artiklite lehekülje JSON-ina (esilehe lõputu voo jaoks).
# Kasutus: cgi-bin/articles.py?limit=5&offset=0
# Autor: Kaur Ilison
import os
from urllib.parse import parse_qs

from common import get_articles, int_param, send_json

form = parse_qs(os.environ.get("QUERY_STRING", ""))
limit = int_param(form, "limit", 5, 1, 50)
offset = int_param(form, "offset", 0, 0, 1_000_000)

try:
    send_json(get_articles(limit, offset))
except Exception as error:
    send_json({"error": str(error)}, "500 Internal Server Error")
