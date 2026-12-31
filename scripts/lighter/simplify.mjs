import fs from "node:fs";
import { MeshoptSimplifier } from "three/examples/jsm/libs/meshopt_simplifier.module.js";

const [folder] = process.argv.slice(2);
const { pieces } = JSON.parse(fs.readFileSync(`${folder}/pieces.json`, "utf8"));
const read = (name, Kind) => { const b = fs.readFileSync(`${folder}/${name}`); return new Kind(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); };
await MeshoptSimplifier.ready;
for (const { name, triangles, worn, attributes } of pieces) {
  const [indices, error] = MeshoptSimplifier.simplifyWithAttributes(
    read(`${name}.faces`, Uint32Array), read(`${name}.places`, Float32Array), 3, read(`${name}.attributes`, Float32Array), attributes, Array(attributes).fill(1), worn ? read(`${name}.seams`, Uint8Array) : null, triangles * 3, 1, worn ? ["Permissive", "RegularizeLight"] : ["LockBorder", "RegularizeLight"],
  );
  fs.writeFileSync(`${folder}/${name}.fewer`, Buffer.from(indices.buffer, indices.byteOffset, indices.byteLength));
  console.log(name, indices.length / 3, "triangles, error", error.toFixed(5));
}
