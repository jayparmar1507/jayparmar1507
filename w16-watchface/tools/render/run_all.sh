#!/bin/bash
# Renders every layer of the movement with Blender's Python module (bpy). Takes hours on a CPU.
set -euo pipefail
cd "$(dirname "$0")"
for m in sprites case aod date needle bezel; do python layers.py $m; done
python anim.py idle out/idle
python anim.py rev out/rev
