#!/usr/bin/env bash
# Salamander Grand Piano (Yamaha C5, Alexander Holm; samples public domain since 2022), ~700 MB of FLAC
set -e
cd "$(dirname "$0")"
git clone --depth 1 https://github.com/sfzinstruments/SalamanderGrandPiano piano
