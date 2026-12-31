# Game Character Pipeline

A coding-agent skill for building and repairing rigged 3D game characters. Start with [SKILL.md](SKILL.md) for the workflow, or run the small local example to inspect a character in motion.

![The example mannequin in the body, clothing, animation, reduced mesh, weight and edge views](docs/sample.png)

The guides cover topology, skinning, cloth contact, walk diagnosis, performance and technical videos. The example builds a mannequin with a vest and a lined cape. Its standalone viewer plays procedural clips and displays skin weights and mesh edges. Both exported GLBs contain a skinned rig **without animation clips**. The viewer implements motion, breathing and secondary cloth movement. The advanced character fitting and video workflows are guides.

## Use the skill

Copy the entire `game-character-pipeline` directory into a skills directory supported by your agent. For a personal Codex installation, use `~/.agents/skills/game-character-pipeline/SKILL.md` as the entry point. Keep the references and scripts beside it. In a new session, try this request.

> Use $game-character-pipeline to diagnose a floating cape clasp in my existing character. Preserve the approved body and compare the fit at rest and with the arm raised.

The guides work independently of the sample. Run the example in a writable project copy. Use your own project files when working on a real character.

## Tools

| Task | Requirements |
| --- | --- |
| Read or apply the guides | A Markdown reader or compatible coding agent |
| Generate the example | Blender with its glTF exporter and NumPy, plus a POSIX shell |
| Fit and reduce assets | Python 3.11+ with [NumPy, SciPy and Pillow](scripts/requirements.txt), Node.js 22.12+ and npm. Three.js supplies meshoptimizer. |
| Bundle and type-check the viewer | Three.js, Vite and TypeScript from the [locked npm dependencies](scripts/package-lock.json) |
| Inspect the HTML | A WebGL 2 browser with WebP support |
| Export poses and check the example | The same Node.js and Python environments. No browser needed. |
| Optional scripted stills | Google Chrome through `scripts/shot.sh` if the project permits external browser automation |
| Optional alternative cloth solver | A compatible adapter using the [solver data format](references/cloth.md#bundled-tools) |

All processing runs locally. No account, API key, paid generator or hosted service is required. Package installation needs a registry connection or a primed package cache.

## Build the example

Tested on macOS with Blender 5.3, Python 3.14 and Node.js 26. Put `blender` on your path or set `BLENDER` to its executable. From the project root, run the following commands in the same shell.

```sh
cd scripts
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
./build.sh
npm run check
```

Open `out/champion.html` from the scripts directory. Choose **Walk** and toggle **Clothes**, **Lighter**, **Weights** and **Wireframe**. While viewing weights, double-click a body part to inspect one bone or double-click the background to return to the overview. The full mesh edge view estimates quad boundaries from triangle pairs. Use [source polygon correspondence](references/showcase.md) for an exact topology breakdown.

The build also writes `out/champion.glb` and `out/champion-light.glb`. The performance panel estimates visible texture storage as RGBA8 including mipmaps. Measure GPU residency and extra passes separately in the game.

## Verify the example

`npm run check` runs TypeScript checks and generates `out/pictures/poses.json` from the full rig. It checks the exported meshes, weights, inverse binds, embedded assets, licence notices and 19 poses. The cloth check flags penetration deeper than 0.5 mm within its search range. It checks selected points on the full model. Inspect the lighter model, air gaps, self-collision and continuous movement separately. See [verification](references/checking.md).

To inspect the penetration report separately after a rebuild, run these commands in `scripts/` with the virtual environment active.

```sh
node viewer/poses.mjs
python tailor/through.py out/pictures/poses.json
```

## Rebuild clothing

The build reuses `scripts/cloth_shape.py`. After changing body geometry or a pattern, regenerate the vest before the cape so the outer layer settles against the new inner layer. Run from `scripts/`.

```sh
"${BLENDER:-blender}" -b --factory-startup --python-exit-code 1 --python tailor/sew.py -- vest cape
./build.sh
npm run check
```

## Adapt the example

| Change | Keep these files in sync under `scripts/` |
| --- | --- |
| Body and rig | `figure.py`, `rig.py`, `skin.py` and joint names in `viewer/clips.ts`, `viewer/swinging.ts` and `torso.py` |
| Clothing | Patterns in `tailor/`, layer and binding rules in `dressing.py` and `riding.py`, coverage in `tailor/through.py` |
| Parts and budgets | `champion.py`, `lighter/lighten.py`, `viewer/main.ts` and `viewer/budget.ts` |
| Sample checks | Update expected parts and poses in `verify.py` when you change the mannequin or clips. |

## Licence

[MIT](LICENSE). See [third-party software](THIRD_PARTY.md) for the dependencies and generated viewer notices. Share the source and your own authorised assets. Keep generated files, local environments and dependency folders out of source archives.
