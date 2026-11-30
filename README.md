# Fintrack – rahandusuudiste veebileht

Tiim: Kaur Ilison, Timur Trofimov

## Mida leht tutvustab?

Fintrack on rahandus- ja majandusuudiste koondleht. Uudised kogutakse RSS-voogudest
(CNBC, Financial Times, Forbes, BBC jt) ning kuvatakse ühes lõputus voos. Kasutaja saab
valida huvipakkuvad kategooriad (poliitika, äri, tehnoloogia jne) ja lisada ka enda
kategooriaid – kohalik tehisintellekti mudel (Julia-1) valib iga pealkirja jaoks sobivaima
kategooria ning leht näitab ainult sobivaid uudiseid. Eesmärk on aidata kasutajal leida
talle vajalik info kiiresti.

## Lehed

- `index.html` – esileht: lõputu uudistevoog
- `categories.html` – kategooriate valik ja otsing
- `selgitus.html` – selgitus, kuidas leht töötab

## Tehnoloogiad

HTML, CSS ja JavaScript (ilma raamistiketa); Python serveripool (SQLite, RSS-parser,
kategoriseerimismudel).

## Käivitamine

```
pip install -r requirements.txt
cd backend
python rss_feed_parser.py   # kogub uudised andmebaasi
python server.py            # käivitab serveri (ainult standardteek): http://localhost:8000
```

Mudeli kaust `backend/Julia-1` ei ole repositooriumis (liiga suur) ja tuleb eraldi lisada.

## Tööjaotus

- **Kaur Ilison** – serveripool (RSS-parser, andmebaas, API, mudeli kasutus), esileht,
  kategooriate leht, üldine stiil
- **Timur Trofimov** – selgituse leht, kategooriate lehe veakäsitlus