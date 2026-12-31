#!/usr/bin/env bash
# Download the reference material and verify it against SOURCES.sha256.
# Downloads go to reference/ (git-ignored). Nothing is executed here.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p reference/sange
fetch() { curl -sL --max-time 60 -o "$2" "$1"; }
fetch https://raw.githubusercontent.com/TryItOnline/malbolge/master/malbolge.c reference/orig_malbolge.c
for f in malbolge.c malbolge.txt README.txt answer.mal bb.mal copy.mal nop.mal; do
  fetch "https://esoteric.sange.fi/orphaned/malbolge/$f" "reference/sange/$f"
done
shasum -a 256 -c SOURCES.sha256
