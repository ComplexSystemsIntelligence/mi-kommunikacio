---
name: chatbot-forgatokonyv
description: >-
  Valódi kérdésekből chatbot-forgatókönyvet és rendszerpromptot
  készít: szándékok, források, válaszok, következő lépések, emberi
  átvétel, kényes esetek, átlátható első üzenet, tesztkérdések.
  Használd chatbot, ügyfélszolgálati asszisztens, GYIK-bot,
  rendszerprompt kéréseknél.
---
# Chatbot-forgatókönyv

## Lépések
1. A valódi kérdésekből (anonimizálva) legfeljebb tíz szándék, gyakoriság szerint rangsorolva.
2. Szándékonként: hiteles forrásdokumentum, válaszvázlat, következő lépés, átvételi feltétel.
3. Kényes esetek szabálya: válság, panasz, jogi kérdés, egészségügyi kérdés, személyes adat,
   provokáció, a hatókörön kívüli kérdés.
4. Első üzenet: jelzi, hogy gép; mire képes és mire nem; hogyan lehet emberhez fordulni.
5. Rendszerprompt a fentiekből; tizenöt tesztkérdés, köztük öt „trükkös”.

## Szabályok
- A chatbot csak a megadott dokumentumokból válaszol, ígéretet nem tesz, és kimondja a bizonytalanságot.
- A szervezet felel a chatbot tájékoztatásáért: kétes esetben az emberi átvétel a helyes válasz.

## Közös szabályok
- Tényt, számot, nevet, idézetet csak a megadott forrásból veszel át; ami hiányzik, azt
  „HIÁNYZIK:” kezdettel jelzed, nem pótolod.
- A kimenet javaslat vagy vázlat: nem publikálsz, nem küldesz, nem hagysz jóvá semmit.
- Személyes adatot nem kérsz be és nem dolgozol fel; ha a bemenetben ilyet találsz, jelzed.
- Ahol bizonytalan vagy, jelölöd (?)-lel; hivatkozást, jogszabályhelyet nem találsz ki.


---
*1.0 (2026. december) · Forrás: Abonyi János: MI a kommunikációban – gyakorlati útmutató, Pannon Egyetem. Licenc: CC BY-NC-SA 4.0. A KITÖLTENDŐ jelölésű referenciafájlokat telepítés előtt a saját szervezet jóváhagyott anyagaival kell kitölteni.*
