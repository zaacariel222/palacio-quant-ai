// Pipeline de otimização dos ativos 3D do escritório virtual.
//
// - Lê os GLBs originais (CC0) baixados das fontes oficiais.
// - Aplica prune + dedup (remove nós/materiais mortos, deduplica acessórios).
// - Grava .gltf com buffers e imagens embutidos (data URI): arquivo de
//   texto válido, carregável pelo GLTFLoader do Three.js sem arquivos
//   externos e versionável no GitHub sem LFS.
// - Extrai as animações de escritório das bibliotecas UAL1/UAL2.
//
// Uso: node scripts/build-assets.mjs
import { NodeIO } from '@gltf-transform/core';
import { KHRDracoMeshCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { prune, dedup, draco, quantize, resample, weld } from '@gltf-transform/functions';
import { mkdir, writeFile, readFile } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
import draco3d from 'draco3d';

const io = new NodeIO()
  .registerExtensions([KHRDracoMeshCompression, KHRMeshQuantization])
  .registerDependencies({ 'draco3d.encoder': await draco3d.createEncoderModule() });

async function writeEmbedded(doc, outPath) {
  const { json, resources } = await io.writeJSON(doc);
  for (const buffer of json.buffers ?? []) {
    if (buffer.uri && resources[buffer.uri]) {
      buffer.uri = `data:application/octet-stream;base64,${Buffer.from(resources[buffer.uri]).toString('base64')}`;
    }
  }
  for (const image of json.images ?? []) {
    if (image.uri && resources[image.uri]) {
      const mime = image.mimeType ?? 'image/png';
      image.uri = `data:${mime};base64,${Buffer.from(resources[image.uri]).toString('base64')}`;
    }
  }
  await mkdir(dirname(outPath), { recursive: true });
  await writeFile(outPath, JSON.stringify(json));
  return (await readFile(outPath)).length;
}

async function optimizeModel(srcPath, outPath) {
  const doc = await io.read(srcPath);
  await doc.transform(dedup(), prune());
  const bytes = await writeEmbedded(doc, outPath);
  console.log(`${outPath.replace(root + '/', '')}: ${(bytes / 1024).toFixed(1)} KB`);
  return bytes;
}

const F = 'extracted/kenney_furniture-kit/Models/GLTF format';
const N = 'extracted/kenney_nature-kit/Models/GLTF format';
const C = 'extracted/kenney_car-kit/Models/GLB format';
const B = 'extracted/kenney_city-kit-commercial/Models/GLB format';

const furniture = [
  'desk', 'deskCorner', 'chairDesk', 'chair', 'chairModernCushion',
  'computerScreen', 'computerKeyboard', 'computerMouse', 'laptop',
  'table', 'bookcaseOpen', 'bookcaseClosedWide', 'cabinetTelevision',
  'loungeSofa', 'loungeChair', 'loungeDesignSofa', 'plantSmall1',
  'plantSmall2', 'plantSmall3', 'pottedPlant', 'lampRoundFloor',
  'lampSquareTable', 'rugRectangle', 'rugRound', 'sideTable',
  'coatRackStanding', 'kitchenCoffeeMachine', 'books', 'cardboardBoxClosed',
];
const environment = [
  'tree_default', 'tree_detailed', 'tree_oak', 'tree_cone', 'tree_fat',
  'tree_palm', 'tree_palmBend', 'tree_blocks', 'tree_default_fall',
];
const buildings = [
  'building-a', 'building-b', 'building-c', 'building-d', 'building-e',
  'building-skyscraper-a', 'building-skyscraper-b', 'building-skyscraper-c',
  'low-detail-building-a', 'low-detail-building-wide-a',
];
const vehicles = ['sedan', 'sedan-sports', 'suv', 'suv-luxury', 'taxi', 'van', 'delivery', 'police', 'truck'];

const kebab = (s) => s.replace(/([a-z0-9])([A-Z])/g, '$1-$2').toLowerCase();
let total = 0;
for (const name of furniture) total += await optimizeModel(join(root, F, `${name}.glb`), join(root, 'repo/assets/furniture', `${kebab(name)}.gltf`));
for (const name of environment) total += await optimizeModel(join(root, N, `${name}.glb`), join(root, 'repo/assets/environment', `${kebab(name)}.gltf`));
for (const name of buildings) total += await optimizeModel(join(root, B, `${name}.glb`), join(root, 'repo/assets/environment', `${name}.gltf`));
for (const name of vehicles) total += await optimizeModel(join(root, C, `${name}.glb`), join(root, 'repo/assets/vehicles', `${name}.gltf`));

// Animações de escritório (UAL1 + UAL2) sobre o manequim universal.
const OFFICE_CLIPS = new Set([
  'Walk_Loop', 'Walk_Formal_Loop', 'Jog_Fwd_Loop', 'Idle_Loop', 'Idle_Talking_Loop',
  'Sitting_Enter', 'Sitting_Exit', 'Sitting_Idle_Loop', 'Sitting_Talking_Loop',
  'Interact', 'PickUp_Table', 'Dance_Loop',
  'Idle_FoldArms_Loop', 'Idle_TalkingPhone_Loop', 'Yes', 'Walk_Carry_Loop',
]);
for (const lib of ['UAL1_Standard.glb', 'UAL2_Standard.glb']) {
  const doc = await io.read(join(root, 'downloads', lib));
  for (const anim of doc.getRoot().listAnimations()) {
    if (!OFFICE_CLIPS.has(anim.getName())) {
      for (const channel of anim.listChannels()) channel.dispose();
      for (const sampler of anim.listSamplers()) sampler.dispose();
      anim.dispose();
    }
  }
  await doc.transform(dedup(), prune(), resample(), weld(), quantize(), draco());
  const out = join(root, 'repo/assets/animations', lib.replace('_Standard.glb', '-office.gltf').toLowerCase());
  total += await writeEmbedded(doc, out);
  console.log(`${out.replace(root + '/', '')}: clipes de escritório extraídos`);
}

// Manequim universal como personagem-base (placeholder rigged).
{
  const doc = await io.read(join(root, 'downloads/UAL1_Standard.glb'));
  for (const anim of doc.getRoot().listAnimations()) {
    for (const channel of anim.listChannels()) channel.dispose();
    for (const sampler of anim.listSamplers()) sampler.dispose();
    anim.dispose();
  }
  await doc.transform(dedup(), prune(), weld(), quantize(), draco());
  total += await writeEmbedded(doc, join(root, 'repo/assets/characters/mannequin-universal.gltf'));
  console.log('repo/assets/characters/mannequin-universal.gltf: personagem-base');
}

console.log(`Total otimizado: ${(total / 1024 / 1024).toFixed(2)} MB`);
