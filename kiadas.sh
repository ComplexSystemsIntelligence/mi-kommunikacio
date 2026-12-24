#!/usr/bin/env bash
# Kiadás előkészítése: a teljes webhely fordítása, majd a PDF- és EPUB-fájlok bemásolása a kiadas/ mappába,
# hogy a GitHub-kiadás forráscsomagjával a Zenodo az olvasható könyvet is archiválja.
# Előtte frissítendő: a CITATION.cff (version, date-released) és a _shared/latex/preamble.tex \peverzio sora.
set -euo pipefail
cd "$(dirname "$0")"
./build.sh
python3 en/build.py site
mkdir -p kiadas
cp _site/kezikonyv/mi-a-kommunikacioban.pdf kiadas/mi-a-kommunikacioban-kezikonyv.pdf
cp _site/kezikonyv/mi-a-kommunikacioban.epub kiadas/mi-a-kommunikacioban-kezikonyv.epub
cp _site/gyakorlat/mi-a-kommunikacioban-gyakorlat.pdf kiadas/mi-a-kommunikacioban-gyakorlat.pdf
# angol kiadás
cp _site/en/handbook/ai-in-communication.pdf kiadas/ai-in-communication-handbook.pdf
cp _site/en/handbook/ai-in-communication.epub kiadas/ai-in-communication-handbook.epub
cp _site/en/practice/ai-in-communication-practice.pdf kiadas/ai-in-communication-practice.pdf
ls -la kiadas
