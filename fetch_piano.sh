#!/usr/bin/env bash
# Salamander Grand Piano (Yamaha C5, Alexander Holm; CC BY 3.0), ~700 MB of FLAC
set -e
cd "$(dirname "$0")"
git clone --depth 1 https://github.com/sfzinstruments/SalamanderGrandPiano piano
