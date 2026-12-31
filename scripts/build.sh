#!/bin/sh
# build.sh : clothes if they are missing, the character, the lighter version and the page. PYTHON needs numpy, scipy and pillow.
set -e
cd "$(dirname "$0")"
[ -f cloth_shape.py ] || "${BLENDER:-blender}" -b --factory-startup --python-exit-code 1 --python tailor/sew.py -- vest cape
"${BLENDER:-blender}" -b --factory-startup --python-exit-code 1 --python champion.py
"${PYTHON:-python3}" lighter/lighten.py
node viewer/make.mjs
