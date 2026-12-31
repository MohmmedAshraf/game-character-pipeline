#!/bin/sh
# shot.sh <WxH> "<out.png>::<hash>" ... : pictures of the page, written to $SHOTS or out/pictures
here="$(cd "$(dirname "$0")" && pwd)"
folder="${SHOTS:-$here/out/pictures}"
mkdir -p "$folder"
exec node "$here/viewer/shoot.mjs" "$here/out/champion.html" "$folder" "$@"
