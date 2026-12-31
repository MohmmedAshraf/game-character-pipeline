# Third-party software

The source package includes the skill, original sample code and a sample image. Install dependencies separately. See [the build instructions](README.md#build-the-example) for versions and commands.

| Software | Role |
| --- | --- |
| [Blender](https://www.blender.org/) | Mesh generation, unwrapping, cloth simulation and glTF export |
| [Python](https://www.python.org/), [NumPy](https://numpy.org/), [SciPy](https://scipy.org/) and [Pillow](https://python-pillow.org/) | Geometry processing, numerical checks and texture resizing |
| [Node.js](https://nodejs.org/) and [npm](https://www.npmjs.com/) | Build scripts, pose sampling and package management |
| [Three.js](https://github.com/mrdoob/three.js) | Viewer, glTF loading and skeleton evaluation |
| [meshoptimizer](https://github.com/zeux/meshoptimizer) | Simplification using the module supplied by Three.js |
| [TypeScript](https://www.typescriptlang.org/) and [Vite](https://vite.dev/) | Type checking and bundling |
| [Google Chrome](https://www.google.com/chrome/) | Optional automated still captures only |

The source is distributed under the [project licence](LICENSE). The standalone viewer embeds the models, project code and Three.js. The bundler includes the project and Three.js licence texts in the HTML. Retain those notices when distributing a generated viewer. Review any additional assets or dependencies you add.

## Optional integrations

The sample uses Blender's built-in cloth solver. `CLOTH_SOLVER` runs a user-supplied command that accepts the [two archive paths](references/cloth.md#bundled-tools). An external solver such as [NeDO](https://github.com/zhojyu/nedo) needs its own adapter and setup. No such solver or adapter ships with the example.

The performance and showcase guides discuss gltfpack, KTX2 and WebCodecs as possible choices for other projects. The sample produces WebP textures and a local viewer. It includes no video encoder.
