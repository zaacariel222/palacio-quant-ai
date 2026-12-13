// Gera LOD1 (celular) a partir dos originais do Universal Base Characters.
import { NodeIO } from '@gltf-transform/core';
import { KHRDracoMeshCompression } from '@gltf-transform/extensions';
import { dedup, prune, textureCompress, weld, quantize, draco, simplify } from '@gltf-transform/functions';
import draco3d from 'draco3d';
import { MeshoptSimplifier } from 'meshoptimizer';
import { join } from 'node:path';
import { mkdirSync, writeFileSync } from 'node:fs';

const root = new URL('..', import.meta.url).pathname;
const io = new NodeIO()
  .registerExtensions([KHRDracoMeshCompression])
  .registerDependencies({
    'draco3d.encoder': await draco3d.createEncoderModule(),
    'draco3d.decoder': await draco3d.createDecoderModule(),
  });
await MeshoptSimplifier.ready;

async function writeEmbedded(doc, outPath) {
  const { json, resources } = await io.writeJSON(doc);
  for (const buffer of json.buffers || []) {
    const bytes = resources[buffer.uri];
    buffer.uri = `data:application/octet-stream;base64,${Buffer.from(bytes).toString('base64')}`;
    buffer.byteLength = bytes.byteLength;
  }
  for (const image of json.images || []) {
    if (image.uri && resources[image.uri]) {
      const mime = image.mimeType || 'image/webp';
      image.uri = `data:${mime};base64,${Buffer.from(resources[image.uri]).toString('base64')}`;
    }
  }
  mkdirSync(join(outPath, '..'), { recursive: true });
  const text = JSON.stringify(json);
  writeFileSync(outPath, text);
  return text.length;
}

const UBC = 'extracted/ubc/Universal Base Characters[Standard]';
const jobs = [
  [join(UBC, 'Base Characters/Godot - UE/Superhero_Male_FullBody.gltf'), 'body-male-lod1'],
  [join(UBC, 'Base Characters/Godot - UE/Superhero_Female_FullBody.gltf'), 'body-female-lod1'],
];
const hairs = ['Hair_SimpleParted', 'Hair_Long', 'Hair_Buzzed', 'Hair_BuzzedFemale', 'Hair_Buns', 'Hair_Beard', 'Eyebrows_Regular', 'Eyebrows_Female'];
const kebab = (s) => s.replace(/([a-z])([A-Z])/g, '$1-$2').toLowerCase();
for (const h of hairs) jobs.push([join(UBC, 'Hairstyles/Rigged to Head Bone/glTF (Godot -Unreal)', `${h}.gltf`), `${kebab(h)}-lod1`]);

for (const [src, out] of jobs) {
  const doc = await io.read(join(root, src));
  await doc.transform(
    dedup(), prune(),
    textureCompress({ targetFormat: 'webp', resize: [512, 512] }),
    weld(),
    simplify({ simplifier: MeshoptSimplifier, ratio: 0.5, error: 0.001 }),
    quantize(), draco(),
  );
  const bytes = await writeEmbedded(doc, join(root, 'repo/assets/characters/lod', `${out}.gltf`));
  console.log(`repo/assets/characters/lod/${out}.gltf: ${(bytes / 1024).toFixed(1)} KB`);
}
