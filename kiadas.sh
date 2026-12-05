#!/usr/bin/env bash
# Kiadás előkészítése: a teljes webhely fordítása, majd a PDF- és EPUB-fájlok bemásolása a kiadas/ mappába,
# hogy a GitHub-kiadás forráscsomagjával a Zenodo az olvasható könyvet is archiválja.
# Előtte frissítendő: a CITATION.cff (version, date-released) és a _shared/latex/preamble.tex \peverzio sora.
set -euo pipefail
cd "$(dirname "$0")"
./build.sh
mkdir -p kiadas
cp _site/kezikonyv/mi-a-kommunikacioban.pdf kiadas/mi-a-kommunikacioban-kezikonyv.pdf
cp _site/kezikonyv/mi-a-kommunikacioban.epub kiadas/mi-a-kommunikacioban-kezikonyv.epub
cp _site/gyakorlat/mi-a-kommunikacioban-gyakorlat.pdf kiadas/mi-a-kommunikacioban-gyakorlat.pdf
ls -la kiadas
