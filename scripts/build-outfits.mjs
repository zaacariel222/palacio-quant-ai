// Gera roupas e acessórios 3D skinned a partir da geometria dos corpos UBC.
// Técnica: cascas (shells) offsetadas da malha do corpo, herdando JOINTS/WEIGHTS
// (acompanham o esqueleto sem atravessamento relevante) + acessórios rígidos
// skinned a um osso. Saída: corpos vestidos com animações, por arquétipo.
import { NodeIO } from '@gltf-transform/core';
import { KHRDracoMeshCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { quantize, draco } from '@gltf-transform/functions';
import draco3d from 'draco3d';
import { join } from 'node:path';
import { mkdirSync, writeFileSync } from 'node:fs';

const root = new URL('..', import.meta.url).pathname;
const io = new NodeIO()
  .registerExtensions([KHRDracoMeshCompression, KHRMeshQuantization])
  .registerDependencies({
    'draco3d.encoder': await draco3d.createEncoderModule(),
    'draco3d.decoder': await draco3d.createDecoderModule(),
  });

async function writeEmbedded(doc, outPath) {
  const { json, resources } = await io.writeJSON(doc);
  for (const buffer of json.buffers || []) {
    const bytes = resources[buffer.uri];
    buffer.uri = `data:application/octet-stream;base64,${Buffer.from(bytes).toString('base64')}`;
    buffer.byteLength = bytes.byteLength;
  }
  for (const image of json.images || []) {
    if (image.uri && resources[image.uri]) {
      image.uri = `data:${image.mimeType || 'image/webp'};base64,${Buffer.from(resources[image.uri]).toString('base64')}`;
    }
  }
  mkdirSync(join(outPath, '..'), { recursive: true });
  const text = JSON.stringify(json);
  writeFileSync(outPath, text);
  return text.length;
}

const REGIONS = {
  torso: ['pelvis', 'spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r', 'neck_01'],
  armUpper: ['upperarm_l', 'upperarm_r'],
  armLower: ['lowerarm_l', 'lowerarm_r'],
  legs: ['thigh_l', 'thigh_r', 'calf_l', 'calf_r'],
  feet: ['foot_l', 'foot_r', 'ball_l', 'ball_r', 'ball_leaf_l', 'ball_leaf_r'],
};

function dominantJoint(joints, weights, v, jointNames) {
  let best = 0, bestW = -1;
  for (let k = 0; k < 4; k++) {
    const w = weights[v * 4 + k];
    if (w > bestW) { bestW = w; best = joints[v * 4 + k]; }
  }
  return jointNames[best];
}

function dequantScale(accessor) {
  // Corpos UBC quantizados (KHR_mesh_quantization): int16 normalizado = metros (volume 1.0).
  // Sem desquantizar, as cascas saem 32767x maiores e somem na renderização.
  if (!accessor.getNormalized()) return 1;
  const ct = accessor.getComponentType();
  if (ct === 5122) return 1 / 32767; // SHORT
  if (ct === 5120) return 1 / 127; // BYTE
  if (ct === 5123) return 1 / 65535; // UNSIGNED_SHORT
  if (ct === 5121) return 1 / 255; // UNSIGNED_BYTE
  return 1;
}

function shellMesh(doc, bodyPrim, jointNames, regionNames, offset, colorFn) {
  const posAcc = bodyPrim.getAttribute('POSITION');
  const norAcc = bodyPrim.getAttribute('NORMAL');
  const ps = dequantScale(posAcc), ns = dequantScale(norAcc);
  const posRaw = posAcc.getArray(), norRaw = norAcc.getArray();
  const pos = new Float32Array(posRaw.length), nor = new Float32Array(norRaw.length);
  for (let i = 0; i < posRaw.length; i++) pos[i] = posRaw[i] * ps;
  for (let v = 0; v < norRaw.length / 3; v++) {
    let nx = norRaw[v * 3] * ns, ny = norRaw[v * 3 + 1] * ns, nz = norRaw[v * 3 + 2] * ns;
    const len = Math.hypot(nx, ny, nz) || 1;
    nor[v * 3] = nx / len; nor[v * 3 + 1] = ny / len; nor[v * 3 + 2] = nz / len;
  }
  const jnt = bodyPrim.getAttribute('JOINTS_0').getArray();
  const wgt = bodyPrim.getAttribute('WEIGHTS_0').getArray();
  const idx = bodyPrim.getIndices().getArray();
  const region = new Set(regionNames);
  const dom = [];
  for (let v = 0; v < pos.length / 3; v++) dom.push(dominantJoint(jnt, wgt, v, jointNames));
  const tris = [];
  for (let t = 0; t < idx.length; t += 3) {
    const [a, b, c] = [idx[t], idx[t + 1], idx[t + 2]];
    if (region.has(dom[a]) && region.has(dom[b]) && region.has(dom[c])) tris.push(a, b, c);
  }
  if (!tris.length) return null;
  const used = [...new Set(tris)];
  const remap = new Map(used.map((v, i) => [v, i]));
  const P = [], N = [], J = [], W = [], C = [];
  for (const v of used) {
    const x = pos[v * 3], y = pos[v * 3 + 1], z = pos[v * 3 + 2];
    const nx = nor[v * 3], ny = nor[v * 3 + 1], nz = nor[v * 3 + 2];
    P.push(x + nx * offset, y + ny * offset, z + nz * offset);
    N.push(nx, ny, nz);
    for (let k = 0; k < 4; k++) { J.push(jnt[v * 4 + k]); W.push(wgt[v * 4 + k]); }
    const col = colorFn(x, y, z, dom[v]);
    C.push(col[0], col[1], col[2]);
  }
  const prim = doc.createPrimitive()
    .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(P)))
    .setAttribute('NORMAL', doc.createAccessor().setType('VEC3').setArray(new Float32Array(N)))
    .setAttribute('JOINTS_0', doc.createAccessor().setType('VEC4').setArray(new Uint16Array(J)))
    .setAttribute('WEIGHTS_0', doc.createAccessor().setType('VEC4').setArray(new Float32Array(W)))
    .setAttribute('COLOR_0', doc.createAccessor().setType('VEC3').setArray(new Float32Array(C)))
    .setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(tris.map((v) => remap.get(v)))));
  return prim;
}

function boxPrim(doc, cx, cy, cz, sx, sy, sz, jointIdx, color, rotY = 0) {
  const hx = sx / 2, hy = sy / 2, hz = sz / 2;
  const corners = [[-hx,-hy,-hz],[hx,-hy,-hz],[hx,hy,-hz],[-hx,hy,-hz],[-hx,-hy,hz],[hx,-hy,hz],[hx,hy,hz],[-hx,hy,hz]];
  const faces = [[0,1,2,0,2,3],[5,4,7,5,7,6],[4,0,3,4,3,7],[1,5,6,1,6,2],[3,2,6,3,6,7],[4,5,1,4,1,0]];
  const cos = Math.cos(rotY), sin = Math.sin(rotY);
  const P = [], N = [], J = [], W = [], C = [], I = [];
  faces.forEach((f, fi) => {
    const base = P.length / 3;
    const n = [[0,0,-1],[0,0,1],[-1,0,0],[1,0,0],[0,1,0],[0,-1,0]][fi];
    for (const ci of f) {
      const [x, y, z] = corners[ci];
      P.push(cx + x * cos - z * sin, cy + y, cz + x * sin + z * cos);
      N.push(n[0], n[1], n[2]);
      J.push(jointIdx, 0, 0, 0); W.push(1, 0, 0, 0);
      C.push(color[0], color[1], color[2]);
    }
    I.push(base, base + 1, base + 2, base + 3, base + 4, base + 5);
  });
  return doc.createPrimitive()
    .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(P)))
    .setAttribute('NORMAL', doc.createAccessor().setType('VEC3').setArray(new Float32Array(N)))
    .setAttribute('JOINTS_0', doc.createAccessor().setType('VEC4').setArray(new Uint16Array(J)))
    .setAttribute('WEIGHTS_0', doc.createAccessor().setType('VEC4').setArray(new Float32Array(W)))
    .setAttribute('COLOR_0', doc.createAccessor().setType('VEC3').setArray(new Float32Array(C)))
    .setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(I)));
}

function torusPrim(doc, cx, cy, cz, r, tube, jointIdx, color, axis = 'z') {
  const seg = 20, tseg = 8, P = [], N = [], J = [], W = [], C = [], I = [];
  for (let i = 0; i <= seg; i++) {
    const a = (i / seg) * Math.PI * 2;
    for (let j = 0; j <= tseg; j++) {
      const b = (j / tseg) * Math.PI * 2;
      let x = (r + tube * Math.cos(b)) * Math.cos(a);
      let y = (r + tube * Math.cos(b)) * Math.sin(a);
      let z = tube * Math.sin(b);
      if (axis === 'x') [x, y, z] = [z, y, x];
      if (axis === 'y') [x, y, z] = [x, z, y];
      P.push(cx + x, cy + y, cz + z);
      const n = [Math.cos(b) * Math.cos(a), Math.cos(b) * Math.sin(a), Math.sin(b)];
      N.push(n[0], n[1], n[2]);
      J.push(jointIdx, 0, 0, 0); W.push(1, 0, 0, 0);
      C.push(color[0], color[1], color[2]);
    }
  }
  for (let i = 0; i < seg; i++) for (let j = 0; j < tseg; j++) {
    const a = i * (tseg + 1) + j, b = a + tseg + 1;
    I.push(a, b, a + 1, b, b + 1, a + 1);
  }
  return doc.createPrimitive()
    .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(P)))
    .setAttribute('NORMAL', doc.createAccessor().setType('VEC3').setArray(new Float32Array(N)))
    .setAttribute('JOINTS_0', doc.createAccessor().setType('VEC4').setArray(new Uint16Array(J)))
    .setAttribute('WEIGHTS_0', doc.createAccessor().setType('VEC4').setArray(new Float32Array(W)))
    .setAttribute('COLOR_0', doc.createAccessor().setType('VEC3').setArray(new Float32Array(C)))
    .setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(I)));
}

function inv4(m) {
  const a = m;
  const b00 = a[0] * a[5] - a[1] * a[4], b01 = a[0] * a[6] - a[2] * a[4], b02 = a[0] * a[7] - a[3] * a[4],
    b03 = a[1] * a[6] - a[2] * a[5], b04 = a[1] * a[7] - a[3] * a[5], b05 = a[2] * a[7] - a[3] * a[6],
    b06 = a[8] * a[13] - a[9] * a[12], b07 = a[8] * a[14] - a[10] * a[12], b08 = a[8] * a[15] - a[11] * a[12],
    b09 = a[9] * a[14] - a[10] * a[13], b10 = a[9] * a[15] - a[11] * a[13], b11 = a[10] * a[15] - a[11] * a[14];
  let det = b00 * b11 - b01 * b10 + b02 * b09 + b03 * b08 - b04 * b07 + b05 * b06;
  det = 1 / det;
  return [
    (a[5] * b11 - a[6] * b10 + a[7] * b09) * det, (a[2] * b10 - a[1] * b11 - a[3] * b09) * det,
    (a[13] * b05 - a[14] * b04 + a[15] * b03) * det, (a[10] * b04 - a[9] * b05 - a[11] * b03) * det,
    (a[6] * b08 - a[4] * b11 - a[7] * b07) * det, (a[0] * b11 - a[2] * b08 + a[3] * b07) * det,
    (a[14] * b02 - a[12] * b05 - a[15] * b01) * det, (a[8] * b05 - a[10] * b02 + a[11] * b01) * det,
    (a[4] * b10 - a[5] * b08 + a[7] * b06) * det, (a[1] * b08 - a[0] * b10 - a[3] * b06) * det,
    (a[12] * b04 - a[13] * b02 + a[15] * b00) * det, (a[9] * b02 - a[8] * b04 - a[11] * b00) * det,
    (a[5] * b07 - a[4] * b09 - a[6] * b06) * det, (a[0] * b09 - a[1] * b07 + a[2] * b06) * det,
    (a[13] * b01 - a[12] * b03 - a[14] * b00) * det, (a[8] * b03 - a[9] * b01 + a[10] * b00) * det,
  ];
}

function bonePos(doc, name) {
  // Posição do osso no espaço bind (origem no quadril), via inversa da IBM.
  // Usar a matriz mundial da cena deslocava os acessórios ~0,95 m para cima.
  const skin = doc.getRoot().listNodes().find((n) => n.getMesh() && /SuperHero/i.test(n.getName())).getSkin();
  const idx = skin.listJoints().findIndex((j) => j.getName() === name);
  const ibm = skin.getInverseBindMatrices().getArray();
  const m = inv4(Array.from(ibm.slice(idx * 16, idx * 16 + 16)));
  return [m[12], m[13], m[14]];
}
function jointIndex(doc, skin, name) {
  return skin.listJoints().findIndex((j) => j.getName() === name);
}

const C = (hex) => [parseInt(hex.slice(1, 3), 16) / 255, parseInt(hex.slice(3, 5), 16) / 255, parseInt(hex.slice(5, 7), 16) / 255];

async function buildOutfit(bodyFile, outfitName, spec) {
  const doc = await io.read(join(root, 'repo/assets/characters', bodyFile));
  const rootNode = doc.getRoot();
  const bodyNode = rootNode.listNodes().find((n) => n.getMesh() && /SuperHero/i.test(n.getName()));
  const skin = bodyNode.getSkin();
  const jointNames = skin.listJoints().map((j) => j.getName());
  const bodyPrim = bodyNode.getMesh().listPrimitives()[0];
  const material = doc.createMaterial(`Roupa-${outfitName}`)
    .setBaseColorFactor([1, 1, 1, 1]).setRoughnessFactor(0.85).setMetallicFactor(0.0)
    .setDoubleSided(true);
  const mesh = doc.createMesh(`Outfit-${outfitName}`);
  const add = (prim) => { if (prim) { prim.setMaterial(material); mesh.addPrimitive(prim); } };

  const shirtTriangle = (base) => (x, y, z) => {
    // triângulo da camisa no peito (espaço bind desquantizado: torso y 0–0.77, frente +z)
    return (z > 0.08 && Math.abs(x) < 0.07 && y > 0.35) ? C('#F8FAFC') : C(base);
  };
  const stripe = (base, accent) => (x, y, z) => (y > 0.30 && y < 0.38) ? C(accent) : C(base);

  // torso
  add(shellMesh(doc, bodyPrim, jointNames, REGIONS.torso, spec.torsoOffset || 0.02,
    spec.torsoStyle === 'blazer' ? shirtTriangle(spec.torsoColor)
    : spec.torsoStyle === 'uniforme' ? stripe(spec.torsoColor, spec.accent)
    : () => C(spec.torsoColor)));
  // mangas
  const armRegions = spec.sleeves === 'curta' ? REGIONS.armUpper : [...REGIONS.armUpper, ...REGIONS.armLower];
  add(shellMesh(doc, bodyPrim, jointNames, armRegions, 0.016, () => C(spec.sleeveColor || spec.torsoColor)));
  // calça / saia
  if (spec.skirt) {
    add(shellMesh(doc, bodyPrim, jointNames, ['pelvis', 'thigh_l', 'thigh_r'], 0.05, () => C(spec.torsoColor)));
  } else {
    add(shellMesh(doc, bodyPrim, jointNames, REGIONS.legs, 0.018, () => C(spec.pantsColor)));
    add(shellMesh(doc, bodyPrim, jointNames, ['pelvis'], 0.02, () => C(spec.pantsColor)));
  }
  // sapatos
  add(shellMesh(doc, bodyPrim, jointNames, REGIONS.feet, 0.014, () => C(spec.shoeColor || '#111111')));

  // acessórios
  const chest = bonePos(doc, 'spine_03');
  const head = bonePos(doc, 'Head');
  const handL = bonePos(doc, 'hand_l'), handR = bonePos(doc, 'hand_r');
  const wristL = bonePos(doc, 'lowerarm_l');
  if (spec.tie) {
    add(boxPrim(doc, chest[0], chest[1] + 0.02, chest[2] + 0.135, 0.055, 0.30, 0.015, jointIndex(doc, skin, 'spine_03'), C(spec.tie)));
    add(boxPrim(doc, chest[0], chest[1] + 0.19, chest[2] + 0.13, 0.045, 0.05, 0.02, jointIndex(doc, skin, 'spine_03'), C(spec.tie)));
  }
  if (spec.watch) {
    add(torusPrim(doc, (wristL[0] + handL[0]) / 2, (wristL[1] + handL[1]) / 2, (wristL[2] + handL[2]) / 2, 0.045, 0.012, jointIndex(doc, skin, 'hand_l'), C(spec.watch), 'x'));
  }
  if (spec.glasses) {
    const j = jointIndex(doc, skin, 'Head');
    add(torusPrim(doc, head[0] - 0.045, head[1] + 0.03, head[2] + 0.105, 0.028, 0.004, j, C('#1F2937'), 'z'));
    add(torusPrim(doc, head[0] + 0.045, head[1] + 0.03, head[2] + 0.105, 0.028, 0.004, j, C('#1F2937'), 'z'));
    add(boxPrim(doc, head[0], head[1] + 0.035, head[2] + 0.105, 0.04, 0.006, 0.006, j, C('#1F2937')));
  }
  if (spec.badge) {
    const j = jointIndex(doc, skin, 'spine_03');
    add(boxPrim(doc, chest[0] + 0.09, chest[1] - 0.02, chest[2] + 0.13, 0.05, 0.07, 0.008, j, C('#E0F2FE')));
    add(boxPrim(doc, chest[0] + 0.09, chest[1] + 0.06, chest[2] + 0.125, 0.012, 0.09, 0.006, j, C('#2563EB')));
  }
  if (spec.headset) {
    const j = jointIndex(doc, skin, 'Head');
    add(torusPrim(doc, head[0], head[1] + 0.04, head[2], 0.105, 0.008, j, C('#111827'), 'y'));
    add(boxPrim(doc, head[0] - 0.105, head[1] + 0.01, head[2], 0.02, 0.05, 0.045, j, C('#111827')));
    add(boxPrim(doc, head[0] - 0.08, head[1] - 0.05, head[2] + 0.06, 0.008, 0.008, 0.09, j, C('#111827')));
  }
  if (spec.tablet) {
    add(boxPrim(doc, handR[0], handR[1] - 0.02, handR[2] + 0.06, 0.16, 0.22, 0.012, jointIndex(doc, skin, 'hand_r'), C('#0F172A'), 0.3));
  }

  const node = doc.createNode(`Outfit-${outfitName}`).setMesh(mesh).setSkin(skin);
  bodyNode.getParentNode()?.addChild(node) || doc.getRoot().listScenes()[0].addChild(node);
  await doc.transform(draco());
  const bytes = await writeEmbedded(doc, join(root, 'repo/assets/characters/outfits', `${outfitName}.gltf`));
  console.log(`${outfitName}.gltf: ${(bytes / 1024).toFixed(0)} KB`);
}

const OUTFITS = [
  ['body-male-anim.gltf', 'executivo-m', { torsoStyle: 'blazer', torsoColor: '#1E3A5F', pantsColor: '#16283F', tie: '#7F1D1D', watch: '#C0C0C0' }],
  ['body-female-anim.gltf', 'executivo-f', { torsoStyle: 'blazer', torsoColor: '#1E3A5F', pantsColor: '#16283F', tie: '#7F1D1D', watch: '#C0C0C0' }],
  ['body-male-anim.gltf', 'magnus', { torsoStyle: 'blazer', torsoColor: '#14264A', pantsColor: '#0F1E3A', tie: '#1D4ED8', watch: '#D4AF37' }],
  ['body-male-anim.gltf', 'analista-m', { torsoColor: '#DBEAFE', pantsColor: '#374151', glasses: true, badge: true, headset: true }],
  ['body-female-anim.gltf', 'analista-f', { torsoColor: '#EFF6FF', pantsColor: '#374151', glasses: true, badge: true, headset: true }],
  ['body-male-anim.gltf', 'cientista-m', { torsoColor: '#0F766E', sleeves: 'curta', pantsColor: '#1F2937', tablet: true }],
  ['body-female-anim.gltf', 'cientista-f', { torsoStyle: 'uniforme', torsoColor: '#334155', accent: '#06B6D4', pantsColor: '#1F2937', tablet: true }],
  ['body-male-anim.gltf', 'risco-m', { torsoStyle: 'uniforme', torsoColor: '#1F2937', accent: '#EF4444', pantsColor: '#111827', badge: true, tablet: true }],
  ['body-female-anim.gltf', 'risco-f', { torsoStyle: 'uniforme', torsoColor: '#1F2937', accent: '#EF4444', pantsColor: '#111827', badge: true, tablet: true }],
  ['body-female-anim.gltf', 'recepcionista', { torsoColor: '#14264A', skirt: true, badge: true, headset: true, shoeColor: '#0F1E3A' }],
];
for (const [body, name, spec] of OUTFITS) await buildOutfit(body, name, spec);
console.log('Roupas geradas:', OUTFITS.length);
