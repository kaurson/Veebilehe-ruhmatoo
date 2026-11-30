# Fintrack – rahandusuudised ühes kohas

Tiim: Kaur Ilison ja Timur Trofimov

## Millest leht räägib?

Rahandusuudiseid on igal pool ja neid on palju, nii et huvitava leidmine võtab aega.
Fintrack korjab uudised kokku ühele lehele: need tulevad RSS-voogudest (CNBC, Financial Times,
Forbes, BBC jt) ja neid saab lõputult edasi kerida.

Kasutaja valib, mis teemad teda huvitavad, näiteks poliitika, äri või tehnoloogia. Soovi korral
võib ta panna ka oma kategooria. Iga pealkirja jaoks otsib sobiva kategooria välja väike
tehisintellekti mudel (Julia-1), mis jookseb meie enda serveris, ja leht näitab ainult neid
uudiseid, mis valikuga klapivad. Mõte on, et vajalik info oleks kiiresti käepärast.

## Lehed

- `index.html` – esileht, kus uudised tulevad lõputu kerimisega
- `categories.html` – kategooriate valimine ja otsing
- `selgitus.html` – lühike selgitus, kuidas leht töötab

## Kuidas see tehtud on?

Leht on tehtud puhta HTML-i, CSS-i ja JavaScriptiga, raamistikke me ei kasutanud. Veebileht ise
on staatiline: uudised ja kategooriate otsingu küsib ta eraldi taustaserverilt, mille aadress
on failis `js/config.js` (`API_BASE`).

Taustaserver (Python, FastAPI, SQLite, RSS-parser ja Julia-1) on omaette repositooriumis:
https://github.com/kaurson/fintrack-backend


## Kes mida tegi?

- **Kaur Ilison** – taustaserver (RSS-parser, andmebaas, API ja mudeli kasutus), esileht,
  kategooriate leht ja lehe üldine stiil
- **Timur Trofimov** – selgituse leht ning kategooriate lehe veakäsitlus
