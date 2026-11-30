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

HTML, CSS ja JavaScript (ilma raamistiketa). Veebileht on staatiline ja küsib uudised ning
kategooriate otsingu eraldi taustaserverilt (`js/config.js` failis `API_BASE`).

Taustaserver (Python, FastAPI, SQLite, RSS-parser ja kategoriseerimismudel Julia-1) asub eraldi
repositooriumis: https://github.com/kaurson/fintrack-backend

## Käivitamine

Veebileht: ava `html/static/index.html` serveri kaudu, nt `cd html/static && python3 -m http.server 8080`.
Taustaserveri paigaldus ja käivitamine on kirjeldatud backend-repositooriumi README-s.

## Tööjaotus

- **Kaur Ilison** – serveripool (RSS-parser, andmebaas, API, mudeli kasutus), esileht,
  kategooriate leht, üldine stiil
- **Timur Trofimov** – selgituse leht, kategooriate lehe veakäsitlus