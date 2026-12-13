// QUANT RESEARCH LAB — módulo 3D procedural (sala anexa ao 3º andar do edifício).
// Gera lab-room.gltf com bancadas, servidores, telões nomeados para dados
// dinâmicos (screen_arena, screen_ranking, screen_sherlock, screen_regime)
// e estações dos 8 especialistas. Sem gráficos fictícios gravados.
// Uso: NODE_PATH=~/workspace/palacio-quant-ai-3d/node_modules node build-lab.mjs
import { Document, NodeIO } from '@gltf-transform/core';
import { KHRDracoMeshCompression } from '@gltf-transform/extensions';
import { draco } from '@gltf-transform/functions';
import draco3d from 'draco3dgltf';
import { writeFileSync } from 'node:fs';

const doc = new Document();
const scene = doc.createScene('quant-research-lab');
const buffer = doc.createBuffer();

function mat(name, rgb, rough = 0.6, metal = 0.1, emissive = [0, 0, 0]) {
  return doc.createMaterial(name).setBaseColorFactor([...rgb, 1])
    .setRoughnessFactor(rough).setMetallicFactor(metal).setEmissiveFactor(emissive);
}
const M = {
  floor: mat('floor', [0.16, 0.19, 0.24], 0.5, 0.2),
  wall: mat('wall_glass', [0.55, 0.75, 0.9], 0.15, 0.4),
  graphite: mat('graphite', [0.12, 0.13, 0.16], 0.45, 0.5),
  bench: mat('bench', [0.85, 0.87, 0.9], 0.4, 0.1),
  server: mat('server', [0.08, 0.1, 0.14], 0.35, 0.6),
  led: mat('led_cyan', [0.1, 0.8, 0.9], 0.3, 0.0, [0.1, 0.7, 0.9]),
  screen: mat('screen_dynamic', [0.05, 0.1, 0.2], 0.25, 0.0, [0.05, 0.15, 0.35]),
  accent: mat('accent_violet', [0.45, 0.3, 0.8], 0.4, 0.2, [0.2, 0.1, 0.4]),
};

function box(name, sx, sy, sz, x, y, z, material) {
  const pos = new Float32Array([
    -0.5, -0.5, 0.5, 0.5, -0.5, 0.5, 0.5, 0.5, 0.5, -0.5, 0.5, 0.5,
    -0.5, -0.5, -0.5, -0.5, 0.5, -0.5, 0.5, 0.5, -0.5, 0.5, -0.5, -0.5,
    -0.5, 0.5, -0.5, -0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, -0.5,
    -0.5, -0.5, -0.5, 0.5, -0.5, -0.5, 0.5, -0.5, 0.5, -0.5, -0.5, 0.5,
    0.5, -0.5, -0.5, 0.5, 0.5, -0.5, 0.5, 0.5, 0.5, 0.5, -0.5, 0.5,
    -0.5, -0.5, -0.5, -0.5, -0.5, 0.5, -0.5, 0.5, 0.5, -0.5, 0.5, -0.5,
  ]);
  const idx = new Uint32Array([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7, 8, 9, 10, 8, 10, 11,
    12, 13, 14, 12, 14, 15, 16, 17, 18, 16, 18, 19, 20, 21, 22, 20, 22, 23]);
  const prim = doc.createPrimitive()
    .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(pos).setBuffer(buffer))
    .setIndices(doc.createAccessor().setType('SCALAR').setArray(idx).setBuffer(buffer))
    .setMaterial(material);
  const mesh = doc.createMesh(name).addPrimitive(prim);
  const node = doc.createNode(name).setMesh(mesh).setScale([sx, sy, sz]).setTranslation([x, y, z]);
  scene.addChild(node);
  return node;
}

// Sala 12 x 8 m, pé-direito 3,4 m (mesmo módulo do 3º andar; origem no centro).
box('lab_floor', 12, 0.15, 8, 0, 0.075, 0, M.floor);
box('lab_wall_back', 12, 3.4, 0.15, 0, 1.7, -4, M.wall);
box('lab_wall_left', 0.15, 3.4, 8, -6, 1.7, 0, M.wall);
box('lab_wall_right', 0.15, 3.4, 8, 6, 1.7, 0, M.wall);
box('lab_ceiling_beam', 12, 0.2, 0.4, 0, 3.3, 0, M.graphite);
box('lab_light_strip', 10, 0.05, 0.3, 0, 3.18, 0, M.led);

// Telões dinâmicos na parede dos fundos (superfícies para o frontend).
box('screen_arena', 3.4, 1.9, 0.06, -3.4, 1.9, -3.9, M.screen);
box('screen_ranking', 3.4, 1.9, 0.06, 0, 1.9, -3.9, M.screen);
box('screen_sherlock', 3.4, 1.9, 0.06, 3.4, 1.9, -3.9, M.screen);
box('screen_regime', 2.2, 1.3, 0.06, -5.9, 1.8, 0, M.screen);

// Servidores laterais com LEDs.
for (let i = 0; i < 4; i++) {
  box(`server_rack_${i + 1}`, 0.8, 2.2, 0.6, 5.5, 1.1, -2.4 + i * 1.6, M.server);
  box(`server_led_${i + 1}`, 0.7, 0.06, 0.05, 5.5, 1.9, -2.08 + i * 1.6, M.led);
}

// Bancadas dos 8 especialistas (2 fileiras de 4) com monitores nomeados.
const specialists = ['sherlock', 'darwin', 'argus', 'tempest', 'regime', 'validator', 'cost', 'judge'];
specialists.forEach((name, i) => {
  const row = Math.floor(i / 4), col = i % 4;
  const x = -4.5 + col * 3, z = -1.2 + row * 2.6;
  box(`bench_${name}`, 2.2, 0.08, 0.9, x, 0.75, z, M.bench);
  box(`bench_leg_${name}`, 0.08, 0.75, 0.08, x - 1, 0.37, z, M.graphite);
  box(`screen_${name}`, 0.9, 0.55, 0.04, x, 1.15, z - 0.3, M.screen);
  box(`chair_${name}`, 0.5, 0.08, 0.5, x, 0.45, z + 0.7, M.accent);
});

// Mesa central de simulação (holograma da Arena).
box('arena_table', 3.2, 0.1, 1.6, 0, 0.8, 3.0, M.graphite);
box('arena_hologram', 2.8, 0.5, 1.2, 0, 1.15, 3.0, M.led);

const io = new NodeIO().registerExtensions([KHRDracoMeshCompression])
  .registerDependencies({ 'draco3d.encoder': await draco3d.createEncoderModule() });
await doc.transform(draco());
// Grava como .gltf JSON com buffer embutido (compatível com push UTF-8).
const json = await io.writeJSON(doc);
for (const [name, bytes] of Object.entries(json.resources)) {
  const uri = 'data:application/octet-stream;base64,' + Buffer.from(bytes).toString('base64');
  for (const buf of json.json.buffers || []) if (buf.uri === name) buf.uri = uri;
  for (const img of json.json.images || []) if (img.uri === name) img.uri = uri;
}
const out = JSON.stringify(json.json);
writeFileSync(new URL('./lab-room.gltf', import.meta.url), out);
console.log('lab-room.gltf:', (out.length / 1024).toFixed(0), 'KB; nós:', scene.listChildren().length);
