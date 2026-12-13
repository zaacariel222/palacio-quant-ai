// PALÁCIO QUANT AI 4.0 — edifício corporativo modular (6 andares separáveis).
// Gera módulos GLTF com materiais PBR, interiores mobiliados, telas nomeadas
// para texturas dinâmicas e animações (separação, portas, elevador, veículo).
import { NodeIO } from '@gltf-transform/core';
import { KHRDracoMeshCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { draco, prune } from '@gltf-transform/functions';
import draco3d from 'draco3d';
import { join } from 'node:path';
import { mkdirSync, writeFileSync, readFileSync } from 'node:fs';

const root = new URL('..', import.meta.url).pathname;
const io = new NodeIO()
  .registerExtensions([KHRDracoMeshCompression, KHRMeshQuantization])
  .registerDependencies({
    'draco3d.encoder': await draco3d.createEncoderModule(),
    'draco3d.decoder': await draco3d.createDecoderModule(),
  });

async function writeEmbedded(doc, outPath) {
  await doc.transform(prune(), draco());
  const { json, resources } = await io.writeJSON(doc);
  for (const buffer of json.buffers || []) {
    const bytes = resources[buffer.uri];
    buffer.uri = `data:application/octet-stream;base64,${Buffer.from(bytes).toString('base64')}`;
    buffer.byteLength = bytes.byteLength;
  }
  for (const image of json.images || []) {
    if (image.uri && resources[image.uri]) {
      image.uri = `data:${image.mimeType || 'image/png'};base64,${Buffer.from(resources[image.uri]).toString('base64')}`;
    }
  }
  mkdirSync(join(outPath, '..'), { recursive: true });
  const text = JSON.stringify(json);
  writeFileSync(outPath, text);
  return text.length;
}

// Euler XYZ (radianos) -> quaternion [x,y,z,w] (setRotation exige 4 componentes;
// arrays de 3 geravam rotações inválidas que deformavam folhas e rodas).
function eulerXYZ(x, y, z) {
  const cx = Math.cos(x / 2), sx = Math.sin(x / 2), cy = Math.cos(y / 2), sy = Math.sin(y / 2), cz = Math.cos(z / 2), sz = Math.sin(z / 2);
  return [sx * cy * cz + cx * sy * sz, cx * sy * cz - sx * cy * sz, cx * cy * sz + sx * sy * cz, cx * cy * cz - sx * sy * sz];
}

// ---------- primitivas ----------
function boxPrim(doc, sx, sy, sz, uvScale = 1) {
  const hx = sx / 2, hy = sy / 2, hz = sz / 2;
  const faces = [
    { n: [0, 0, 1], v: [[-hx, -hy, hz], [hx, -hy, hz], [hx, hy, hz], [-hx, hy, hz]] },
    { n: [0, 0, -1], v: [[hx, -hy, -hz], [-hx, -hy, -hz], [-hx, hy, -hz], [hx, hy, -hz]] },
    { n: [1, 0, 0], v: [[hx, -hy, hz], [hx, -hy, -hz], [hx, hy, -hz], [hx, hy, hz]] },
    { n: [-1, 0, 0], v: [[-hx, -hy, -hz], [-hx, -hy, hz], [-hx, hy, hz], [-hx, hy, -hz]] },
    { n: [0, 1, 0], v: [[-hx, hy, hz], [hx, hy, hz], [hx, hy, -hz], [-hx, hy, -hz]] },
    { n: [0, -1, 0], v: [[-hx, -hy, -hz], [hx, -hy, -hz], [hx, -hy, hz], [-hx, -hy, hz]] },
  ];
  const P = [], N = [], UV = [], I = [];
  faces.forEach((f) => {
    const base = P.length / 3;
    f.v.forEach((v, i) => {
      P.push(...v); N.push(...f.n);
      UV.push((i === 1 || i === 2 ? 1 : 0) * uvScale, (i >= 2 ? 1 : 0) * uvScale);
    });
    I.push(base, base + 1, base + 2, base, base + 2, base + 3);
  });
  return doc.createPrimitive()
    .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(P)))
    .setAttribute('NORMAL', doc.createAccessor().setType('VEC3').setArray(new Float32Array(N)))
    .setAttribute('TEXCOORD_0', doc.createAccessor().setType('VEC2').setArray(new Float32Array(UV)))
    .setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(I)));
}

function cylPrim(doc, r, h, seg = 14) {
  const P = [], N = [], UV = [], I = [];
  for (let i = 0; i <= seg; i++) {
    const a = (i / seg) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a);
    P.push(c * r, -h / 2, s * r, c * r, h / 2, s * r);
    N.push(c, 0, s, c, 0, s);
    UV.push(i / seg, 0, i / seg, 1);
  }
  for (let i = 0; i < seg; i++) { const a = i * 2; I.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
  const topC = P.length / 3; P.push(0, h / 2, 0); N.push(0, 1, 0); UV.push(0.5, 0.5);
  for (let i = 0; i < seg; i++) I.push(topC, i * 2 + 3, i * 2 + 1);
  const botC = P.length / 3; P.push(0, -h / 2, 0); N.push(0, -1, 0); UV.push(0.5, 0.5);
  for (let i = 0; i < seg; i++) I.push(botC, i * 2, i * 2 + 2);
  return doc.createPrimitive()
    .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(P)))
    .setAttribute('NORMAL', doc.createAccessor().setType('VEC3').setArray(new Float32Array(N)))
    .setAttribute('TEXCOORD_0', doc.createAccessor().setType('VEC2').setArray(new Float32Array(UV)))
    .setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array(I)));
}

function planePrim(doc, w, h) {
  const P = [-w / 2, -h / 2, 0, w / 2, -h / 2, 0, w / 2, h / 2, 0, -w / 2, h / 2, 0];
  return doc.createPrimitive()
    .setAttribute('POSITION', doc.createAccessor().setType('VEC3').setArray(new Float32Array(P)))
    .setAttribute('NORMAL', doc.createAccessor().setType('VEC3').setArray(new Float32Array([0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1])))
    .setAttribute('TEXCOORD_0', doc.createAccessor().setType('VEC2').setArray(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1])))
    .setIndices(doc.createAccessor().setType('SCALAR').setArray(new Uint32Array([0, 1, 2, 0, 2, 3])));
}

// ---------- materiais ----------
function tex(doc, file) {
  const bytes = readFileSync(join(root, 'repo/assets/textures', file));
  return doc.createTexture(file).setImage(bytes).setMimeType('image/png');
}
function mats(doc) {
  const M = {};
  const mk = (name, color, rough, metal, extra = {}) => {
    const m = doc.createMaterial(name).setBaseColorFactor([...color, extra.alpha ?? 1])
      .setRoughnessFactor(rough).setMetallicFactor(metal);
    if (extra.alpha !== undefined) m.setAlphaMode('BLEND');
    if (extra.emissive) m.setEmissiveFactor(extra.emissive);
    if (extra.double) m.setDoubleSided(true);
    return m;
  };
  M.graphite = mk('GrafiteMetalico', [0.16, 0.18, 0.21], 0.42, 0.85);
  M.white = mk('LajeBranca', [0.94, 0.95, 0.97], 0.55, 0.05);
  M.glass = mk('VidroPanoramico', [0.55, 0.75, 0.9], 0.05, 0.1, { alpha: 0.24, double: true });
  M.glassDark = mk('VidroFume', [0.2, 0.3, 0.42], 0.08, 0.1, { alpha: 0.55, double: true });
  M.gold = mk('DouradoLogo', [0.83, 0.62, 0.18], 0.3, 0.9);
  M.blue = mk('AzulPalacio', [0.05, 0.25, 0.65], 0.4, 0.3);
  M.deskTop = mk('MesaMadeira', [0.45, 0.33, 0.2], 0.6, 0.05);
  M.deskLeg = mk('MesaGrafite', [0.2, 0.21, 0.24], 0.5, 0.6);
  M.chair = mk('CadeiraErgonomica', [0.12, 0.13, 0.16], 0.8, 0.0);
  M.sofa = mk('SofaAzul', [0.1, 0.22, 0.45], 0.9, 0.0);
  M.screenFrame = mk('MonitorMoldura', [0.05, 0.06, 0.08], 0.45, 0.4);
  M.screen = mk('TelaDinamica', [0.02, 0.05, 0.12], 0.25, 0.0, { emissive: [0.05, 0.15, 0.35] });
  M.led = mk('LuminariaLED', [1, 1, 1], 0.4, 0.0, { emissive: [0.9, 0.95, 1.0] });
  M.server = mk('Servidor', [0.08, 0.09, 0.12], 0.5, 0.5);
  M.serverLed = mk('ServidorLED', [0.1, 0.8, 0.4], 0.4, 0.0, { emissive: [0.1, 0.9, 0.4] });
  M.trunk = mk('TroncoPalmeira', [0.4, 0.3, 0.18], 0.9, 0.0);
  M.leaf = mk('FolhaPalmeira', [0.15, 0.45, 0.18], 0.85, 0.0, { double: true });
  M.carBody = mk('Carroceria', [0.7, 0.72, 0.75], 0.25, 0.8);
  M.carBlue = mk('CarroceriaAzul', [0.08, 0.2, 0.5], 0.25, 0.8);
  M.tire = mk('Pneu', [0.05, 0.05, 0.06], 0.95, 0.0);
  M.tile = mk('BanheiroAzulejo', [0.85, 0.9, 0.94], 0.35, 0.05);
  M.porcelain = mk('Louca', [0.96, 0.97, 0.98], 0.25, 0.0);
  M.floorWood = mk('PisoMadeira', [1, 1, 1], 0.65, 0.0);
  M.floorWood.setBaseColorTexture(tex(doc, 'floor-wood.png'));
  M.floorWood.setNormalTexture(tex(doc, 'normal-noise.png'));
  M.floorCarpet = mk('PisoCarpete', [1, 1, 1], 0.95, 0.0);
  M.floorCarpet.setBaseColorTexture(tex(doc, 'floor-carpet.png'));
  M.floorMarble = mk('PisoMarmore', [1, 1, 1], 0.3, 0.05);
  M.floorMarble.setBaseColorTexture(tex(doc, 'floor-marble.png'));
  M.asphalt = mk('Asfalto', [1, 1, 1], 0.95, 0.0);
  M.asphalt.setBaseColorTexture(tex(doc, 'asphalt.png'));
  M.grass = mk('Grama', [1, 1, 1], 0.95, 0.0);
  M.grass.setBaseColorTexture(tex(doc, 'grass.png'));
  M.sidewalk = mk('Calcada', [1, 1, 1], 0.9, 0.0);
  M.sidewalk.setBaseColorTexture(tex(doc, 'sidewalk.png'));
  return M;
}

// ---------- helpers de cena ----------
function addBox(doc, parent, M, mat, sx, sy, sz, x, y, z, name = '', rotY = 0, uv = 1) {
  const mesh = doc.createMesh(name || 'box').addPrimitive(boxPrim(doc, sx, sy, sz, uv).setMaterial(mat));
  const node = doc.createNode(name || 'box').setMesh(mesh).setTranslation([x, y, z]);
  if (rotY) node.setRotation([0, Math.sin(rotY / 2), 0, Math.cos(rotY / 2)]);
  parent.addChild(node);
  return node;
}
function addCyl(doc, parent, mat, r, h, x, y, z, name = '') {
  const mesh = doc.createMesh(name || 'cyl').addPrimitive(cylPrim(doc, r, h).setMaterial(mat));
  const node = doc.createNode(name || 'cyl').setMesh(mesh).setTranslation([x, y, z]);
  parent.addChild(node);
  return node;
}
function addScreen(doc, parent, M, w, h, x, y, z, name, rotY = 0) {
  const g = doc.createNode(name).setTranslation([x, y, z]);
  if (rotY) g.setRotation([0, Math.sin(rotY / 2), 0, Math.cos(rotY / 2)]);
  parent.addChild(g);
  addBox(doc, g, M, M.screenFrame, w + 0.04, h + 0.04, 0.03, 0, 0, -0.01, `${name}_frame`);
  const mesh = doc.createMesh(name).addPrimitive(planePrim(doc, w, h).setMaterial(M.screen));
  const surf = doc.createNode(name).setMesh(mesh).setTranslation([0, 0, 0.012]);
  g.addChild(surf);
  return g;
}
function workstation(doc, parent, M, x, z, rotY, screenName) {
  const g = doc.createNode(`ws_${screenName}`).setTranslation([x, 0, z]);
  g.setRotation([0, Math.sin(rotY / 2), 0, Math.cos(rotY / 2)]);
  parent.addChild(g);
  addBox(doc, g, M, M.deskTop, 1.6, 0.05, 0.8, 0, 0.74, 0, 'mesa');
  addBox(doc, g, M, M.deskLeg, 0.06, 0.72, 0.7, -0.74, 0.37, 0);
  addBox(doc, g, M, M.deskLeg, 0.06, 0.72, 0.7, 0.74, 0.37, 0);
  addScreen(doc, g, M, 0.62, 0.38, 0, 1.08, -0.18, screenName);
  addBox(doc, g, M, M.screenFrame, 0.45, 0.02, 0.16, 0, 0.78, 0.12, 'teclado');
  // cadeira ergonômica
  addBox(doc, g, M, M.chair, 0.5, 0.07, 0.48, 0, 0.48, 0.62, 'cadeira_assento');
  addBox(doc, g, M, M.chair, 0.48, 0.62, 0.07, 0, 0.85, 0.86, 'cadeira_encosto');
  addCyl(doc, g, M.deskLeg, 0.03, 0.45, 0, 0.24, 0.62);
  addCyl(doc, g, M.deskLeg, 0.3, 0.03, 0, 0.03, 0.62);
  return g;
}
function sofa(doc, parent, M, x, z, rotY) {
  const g = doc.createNode('sofa').setTranslation([x, 0, z]);
  g.setRotation([0, Math.sin(rotY / 2), 0, Math.cos(rotY / 2)]);
  parent.addChild(g);
  addBox(doc, g, M, M.sofa, 2.0, 0.4, 0.85, 0, 0.32, 0);
  addBox(doc, g, M, M.sofa, 2.0, 0.55, 0.22, 0, 0.72, -0.34);
  addBox(doc, g, M, M.sofa, 0.22, 0.35, 0.85, -1.0, 0.55, 0);
  addBox(doc, g, M, M.sofa, 0.22, 0.35, 0.85, 1.0, 0.55, 0);
}
function plant(doc, parent, M, x, z, s = 1) {
  const g = doc.createNode('planta').setTranslation([x, 0, z]);
  parent.addChild(g);
  addCyl(doc, g, M.graphite, 0.22 * s, 0.35 * s, 0, 0.18 * s, 0);
  addCyl(doc, g, M.trunk, 0.03 * s, 0.7 * s, 0, 0.65 * s, 0);
  for (let i = 0; i < 5; i++) {
    const leaf = addBox(doc, g, M, M.leaf, 0.08 * s, 0.55 * s, 0.02, Math.cos(i * 1.26) * 0.18 * s, 1.1 * s, Math.sin(i * 1.26) * 0.18 * s);
    leaf.setRotation(eulerXYZ(Math.sin(i) * 0.5, i * 1.26, Math.cos(i) * 0.4));
  }
}
function bathroom(doc, parent, M, x, z) {
  const g = doc.createNode('banheiro').setTranslation([x, 0, z]);
  parent.addChild(g);
  addBox(doc, g, M, M.tile, 2.4, 2.4, 0.08, 0, 1.2, -0.9, 'parede_banheiro');
  addBox(doc, g, M, M.tile, 0.08, 2.4, 1.8, -1.2, 1.2, 0);
  addBox(doc, g, M, M.porcelain, 0.5, 0.45, 0.4, -0.6, 0.22, -0.5, 'vaso');
  addBox(doc, g, M, M.porcelain, 0.55, 0.12, 0.45, 0.5, 0.85, -0.6, 'pia');
  addBox(doc, g, M, M.glassDark, 0.5, 0.7, 0.03, 0.5, 1.5, -0.84, 'espelho');
}
function serverRoom(doc, parent, M, x, z) {
  const g = doc.createNode('sala_servidores').setTranslation([x, 0, z]);
  parent.addChild(g);
  addBox(doc, g, M, M.glassDark, 3.2, 2.4, 0.06, 0, 1.2, 1.1, 'parede_vidro_servidores');
  for (let i = 0; i < 3; i++) {
    addBox(doc, g, M, M.server, 0.7, 2.0, 0.8, -1.0 + i * 1.0, 1.0, -0.2, `rack_${i}`);
    for (let r = 0; r < 6; r++) addBox(doc, g, M, M.serverLed, 0.5, 0.03, 0.02, -1.0 + i * 1.0, 0.4 + r * 0.28, 0.21);
  }
}
function crownLogo(doc, parent, M, x, y, z, s = 1, rotY = 0, posts = 0) {
  const g = doc.createNode('logo_palacio_digital').setTranslation([x, y, z]);
  g.setRotation([0, Math.sin(rotY / 2), 0, Math.cos(rotY / 2)]);
  parent.addChild(g);
  if (posts > 0) {
    // postes de sustentação da base até a laje (evita logotipo flutuando)
    addBox(doc, g, M, M.graphite, 0.09, posts, 0.09, -0.7 * s, -0.14 * s - posts / 2, 0, 'logo_poste_esq');
    addBox(doc, g, M, M.graphite, 0.09, posts, 0.09, 0.7 * s, -0.14 * s - posts / 2, 0, 'logo_poste_dir');
  }
  addBox(doc, g, M, M.gold, 1.6 * s, 0.28 * s, 0.12 * s, 0, 0, 0, 'logo_base');
  addBox(doc, g, M, M.blue, 1.4 * s, 0.2 * s, 0.1 * s, 0, 0.24 * s, 0);
  for (let i = -1; i <= 1; i++) {
    addBox(doc, g, M, M.gold, 0.24 * s, 0.55 * s, 0.12 * s, i * 0.55 * s, 0.55 * s, 0, `logo_ponta_${i + 1}`);
    addCyl(doc, g, M.blue, 0.1 * s, 0.12 * s, i * 0.55 * s, 0.92 * s, 0);
  }
  return g;
}
function palm(doc, parent, M, x, z, h = 4.2) {
  const g = doc.createNode('palmeira').setTranslation([x, 0, z]);
  parent.addChild(g);
  addCyl(doc, g, M.trunk, 0.14, h, 0, h / 2, 0);
  for (let i = 0; i < 7; i++) {
    const a = (i / 7) * Math.PI * 2;
    const leaf = addBox(doc, g, M, M.leaf, 2.2, 0.04, 0.35, Math.cos(a) * 1.0, h + 0.25, Math.sin(a) * 1.0);
    leaf.setRotation(eulerXYZ(Math.sin(a) * 0.45, -a, -Math.cos(a) * 0.45));
  }
}
function car(doc, parent, M, x, z, rotY, mat) {
  const g = doc.createNode('veiculo').setTranslation([x, 0, z]);
  g.setRotation([0, Math.sin(rotY / 2), 0, Math.cos(rotY / 2)]);
  parent.addChild(g);
  addBox(doc, g, M, mat, 1.8, 0.5, 4.4, 0, 0.5, 0, 'carroceria');
  addBox(doc, g, M, M.glassDark, 1.6, 0.45, 2.2, 0, 0.95, -0.2, 'cabine');
  for (const [wx, wz] of [[-0.85, 1.4], [0.85, 1.4], [-0.85, -1.4], [0.85, -1.4]]) {
    const w = addCyl(doc, g, M.tire, 0.33, 0.22, wx, 0.33, wz, 'roda');
    w.setRotation(eulerXYZ(0, 0, Math.PI / 2));
  }
  return g;
}

// ---------- dimensões ----------
const W = 24, D = 16, FH = 3.4, FLOORS = 6;
const DEPTS = [
  { floor: 1, name: 'Recepção e Inteligência de Mercado', agents: ['atlas', 'oracle', 'pulse', 'leviathan', 'macro'], floorMat: 'floorMarble' },
  { floor: 2, name: 'Análise Técnica', agents: ['vision', 'trend', 'volume', 'flow', 'levels'], floorMat: 'floorCarpet' },
  { floor: 3, name: 'Inteligência Quantitativa', agents: ['einstein', 'chronos', 'multiverse', 'neural'], floorMat: 'floorCarpet' },
  { floor: 4, name: 'Proteção Patrimonial', agents: ['guardian', 'capital', 'shield', 'sentinel'], floorMat: 'floorCarpet' },
  { floor: 5, name: 'Conselho Executivo', agents: ['supervisor', 'challenger', 'strategist', 'magnus'], floorMat: 'floorWood' },
  { floor: 6, name: 'Execução e Auditoria', agents: ['executor', 'auditor'], floorMat: 'floorWood' },
];

function buildFloor(doc, M, dept, { withFacade = true } = {}) {
  const g = doc.createNode(`floor-0${dept.floor}`);
  // laje + piso
  addBox(doc, g, M, M.white, W, 0.25, D, 0, -0.125, 0, 'laje');
  addBox(doc, g, M, M[dept.floorMat], W - 0.4, 0.04, D - 0.4, 0, 0.02, 0, 'piso', 0, 10);
  // núcleo (elevador/escada)
  addBox(doc, g, M, M.graphite, 5, FH, 3.6, 0, FH / 2, 0, 'nucleo');
  addBox(doc, g, M, M.glassDark, 1.2, 2.2, 0.08, -1.2, 1.1, 1.85, 'porta_elevador');
  // fachada de vidro com esquadrias
  if (withFacade) {
    const glassY = FH / 2;
    addBox(doc, g, M, M.glass, W, FH - 0.3, 0.06, 0, glassY, D / 2, 'vidro_frente');
    addBox(doc, g, M, M.glass, W, FH - 0.3, 0.06, 0, glassY, -D / 2, 'vidro_fundo');
    addBox(doc, g, M, M.glass, 0.06, FH - 0.3, D, -W / 2, glassY, 0, 'vidro_esquerda');
    addBox(doc, g, M, M.glass, 0.06, FH - 0.3, D, W / 2, glassY, 0, 'vidro_direita');
    for (let x = -W / 2; x <= W / 2; x += 2) {
      addBox(doc, g, M, M.graphite, 0.09, FH, 0.09, x, glassY, D / 2, 'montante');
      addBox(doc, g, M, M.graphite, 0.09, FH, 0.09, x, glassY, -D / 2, 'montante');
    }
    for (let z = -D / 2; z <= D / 2; z += 2) {
      addBox(doc, g, M, M.graphite, 0.09, FH, 0.09, -W / 2, glassY, z, 'montante');
      addBox(doc, g, M, M.graphite, 0.09, FH, 0.09, W / 2, glassY, z, 'montante');
    }
    addBox(doc, g, M, M.graphite, W + 0.1, 0.18, 0.12, 0, FH - 0.1, D / 2, 'viga');
    addBox(doc, g, M, M.graphite, W + 0.1, 0.18, 0.12, 0, FH - 0.1, -D / 2, 'viga');
  }
  // luminárias de teto
  for (let x = -9; x <= 9; x += 4.5) for (let z = -5; z <= 5; z += 5)
    addBox(doc, g, M, M.led, 1.6, 0.05, 0.4, x, FH - 0.06, z, 'luminaria');
  // estações de trabalho dos agentes
  const positions = [[-8.5, -4.5], [-5, -4.5], [-8.5, 4.5], [-5, 4.5], [8.5, -4.5], [5, -4.5], [8.5, 4.5], [5, 4.5]];
  dept.agents.forEach((agent, i) => {
    const [x, z] = positions[i % positions.length];
    workstation(doc, g, M, x, z, z < 0 ? 0 : Math.PI, `screen_${agent}`);
  });
  // telão do departamento
  addScreen(doc, g, M, 2.6, 1.5, 0, 1.9, -D / 2 + 0.25, `screen_dept0${dept.floor}`);
  plant(doc, g, M, -10.8, -6.8); plant(doc, g, M, 10.8, 6.8);
  bathroom(doc, g, M, 9.6, -1.5);
  if (dept.floor === 1) {
    // recepção sofisticada
    const r = doc.createNode('recepcao'); g.addChild(r);
    addBox(doc, r, M, M.white, 4.2, 1.1, 0.9, 0, 0.55, 5.6, 'balcao_recepcao');
    addBox(doc, r, M, M.blue, 4.2, 0.12, 0.95, 0, 1.16, 5.6, 'balcao_tampo');
    crownLogo(doc, r, M, 0, 2.2, -2.0, 1.4);
    addScreen(doc, r, M, 1.8, 1.05, -6, 1.9, 3.2, 'screen_recepcao', 0.5);
    addScreen(doc, r, M, 1.8, 1.05, 6, 1.9, 3.2, 'screen_lobby', -0.5);
    sofa(doc, r, M, -6.5, 6.2, Math.PI); sofa(doc, r, M, 6.5, 6.2, Math.PI);
    // portas automáticas (animáveis no edifício completo)
    addBox(doc, r, M, M.glassDark, 1.1, 2.4, 0.06, -0.56, 1.2, D / 2, 'porta_automatica_esq');
    addBox(doc, r, M, M.glassDark, 1.1, 2.4, 0.06, 0.56, 1.2, D / 2, 'porta_automatica_dir');
  }
  if (dept.floor === 3) serverRoom(doc, g, M, 8.2, 3.4);
  if (dept.floor === 5) {
    // sala de reunião executiva com paredes de vidro
    const m = doc.createNode('sala_reuniao_executiva'); g.addChild(m);
    addBox(doc, m, M, M.glass, 7, 2.6, 0.06, 0, 1.3, 2.2, 'vidro_reuniao');
    addBox(doc, m, M, M.deskTop, 4.6, 0.08, 1.8, 0, 0.76, 4.6, 'mesa_reuniao');
    addBox(doc, m, M, M.deskLeg, 0.15, 0.72, 1.4, -2.0, 0.37, 4.6);
    addBox(doc, m, M, M.deskLeg, 0.15, 0.72, 1.4, 2.0, 0.37, 4.6);
    for (let i = -2; i <= 2; i++) {
      addBox(doc, m, M, M.chair, 0.5, 0.07, 0.48, i * 1.05, 0.48, 3.35, 'cadeira_reuniao');
      addBox(doc, m, M, M.chair, 0.5, 0.07, 0.48, i * 1.05, 0.48, 5.85, 'cadeira_reuniao');
    }
    addScreen(doc, m, M, 3.2, 1.8, 0, 1.9, 7.6, 'screen_meeting', Math.PI);
  }
  if (dept.floor === 6) {
    // cafeteria e sala de descanso
    const c = doc.createNode('cafeteria'); g.addChild(c);
    addBox(doc, c, M, M.white, 3.4, 1.05, 0.8, -8, 0.52, 5.8, 'balcao_cafeteria');
    addBox(doc, c, M, M.graphite, 0.5, 0.45, 0.5, -8.8, 1.28, 5.8, 'maquina_cafe');
    sofa(doc, c, M, 8, 5.6, Math.PI);
    addBox(doc, c, M, M.deskTop, 1.2, 0.05, 0.7, 8, 0.42, 4.4, 'mesa_centro');
    addScreen(doc, c, M, 1.6, 0.95, 10.9, 1.8, 4.6, 'screen_descanso', -Math.PI / 2);
  }
  return g;
}

function buildRoof(doc, M) {
  const g = doc.createNode('building-roof');
  addBox(doc, g, M, M.white, W + 0.6, 0.3, D + 0.6, 0, 0.15, 0, 'laje_cobertura');
  addBox(doc, g, M, M.graphite, W + 0.6, 0.5, 0.15, 0, 0.55, D / 2 + 0.22, 'platibanda');
  addBox(doc, g, M, M.graphite, W + 0.6, 0.5, 0.15, 0, 0.55, -D / 2 - 0.22, 'platibanda');
  addBox(doc, g, M, M.graphite, 0.15, 0.5, D + 0.6, -W / 2 - 0.22, 0.55, 0, 'platibanda');
  addBox(doc, g, M, M.graphite, 0.15, 0.5, D + 0.6, W / 2 + 0.22, 0.55, 0, 'platibanda');
  addBox(doc, g, M, M.graphite, 3.5, 1.1, 2.2, -7, 0.85, -4, 'ar_condicionado');
  addBox(doc, g, M, M.graphite, 3.5, 1.1, 2.2, 7, 0.85, -4, 'ar_condicionado');
  addBox(doc, g, M, M.glassDark, 6, 0.5, 4, 0, 0.55, 3, 'claraboia');
  crownLogo(doc, g, M, 0, 1.11, D / 2 + 0.35, 2.2);
  return g;
}

function buildElevator(doc, M) {
  const g = doc.createNode('elevator');
  addBox(doc, g, M, M.glass, 2.2, FH * FLOORS, 2.2, 0, (FH * FLOORS) / 2, 0, 'shaft_vidro');
  for (let i = 0; i <= FLOORS; i++) addBox(doc, g, M, M.graphite, 2.4, 0.15, 2.4, 0, i * FH, 0, 'anel_elevador');
  const cabin = doc.createNode('elevator_cabin').setTranslation([0, 1.3, 0]);
  g.addChild(cabin);
  addBox(doc, cabin, M, M.white, 1.8, 2.4, 1.8, 0, 0, 0, 'cabine');
  addBox(doc, cabin, M, M.glassDark, 1.5, 2.0, 0.05, 0, 0, 0.92, 'cabine_vidro');
  addBox(doc, cabin, M, M.led, 1.6, 0.06, 1.6, 0, 1.25, 0, 'cabine_luz');
  return g;
}

function buildBase(doc, M) {
  const g = doc.createNode('building-base');
  addBox(doc, g, M, M.white, W + 2, 0.4, D + 2, 0, -0.2, 0, 'base_edificio');
  addBox(doc, g, M, M.graphite, W + 2.4, 0.18, D + 2.4, 0, -0.42, 0, 'fundacao');
  return g;
}

function buildParking(doc, M) {
  const g = doc.createNode('parking');
  addBox(doc, g, M, M.asphalt, 26, 0.06, 12, 0, 0.03, 0, 'asfalto', 0, 8);
  for (let i = 0; i < 8; i++) {
    addBox(doc, g, M, M.white, 0.12, 0.02, 5, -11.2 + i * 3.2, 0.07, -3.2, 'faixa_vaga');
    addBox(doc, g, M, M.white, 0.12, 0.02, 5, -11.2 + i * 3.2, 0.07, 3.2, 'faixa_vaga');
  }
  car(doc, g, M, -8, -3.2, 0, M.carBody);
  car(doc, g, M, -1.6, -3.2, 0, M.carBlue);
  car(doc, g, M, 4.8, 3.2, Math.PI, M.carBody);
  car(doc, g, M, 11.2, 3.2, Math.PI, M.blue);
  return g;
}

function buildLandscape(doc, M) {
  const g = doc.createNode('landscape');
  addBox(doc, g, M, M.grass, 70, 0.05, 46, 0, -0.03, 0, 'gramado', 0, 14);
  addBox(doc, g, M, M.sidewalk, 30, 0.07, 3.4, 0, 0.02, 12.4, 'calcada_frente', 0, 10);
  addBox(doc, g, M, M.sidewalk, 4.5, 0.07, 6, 0, 0.02, 10.4, 'acesso_principal', 0, 3);
  for (const [x, z] of [[-14, 11], [14, 11], [-14, -11], [14, -11], [-18, 4], [18, 4], [-8, 13.5], [8, 13.5]])
    palm(doc, g, M, x, z, 4 + (Math.abs(x) % 3) * 0.4);
  for (const x of [-10, -5, 5, 10]) addBox(doc, g, M, M.leaf, 2.6, 0.7, 0.8, x, 0.35, 9.6, 'cerca_viva');
  for (const x of [-16, 16]) {
    addBox(doc, g, M, M.graphite, 0.12, 3.4, 0.12, x, 1.7, 12.4, 'poste');
    addBox(doc, g, M, M.led, 0.5, 0.08, 0.2, x, 3.45, 12.4, 'luminaria_rua');
  }
  return g;
}

function buildFacade(doc, M) {
  const g = doc.createNode('building-facade');
  for (let f = 0; f < FLOORS; f++) {
    const y = f * FH + FH / 2;
    addBox(doc, g, M, M.glass, W, FH - 0.3, 0.06, 0, y, D / 2, 'vidro');
    addBox(doc, g, M, M.glass, W, FH - 0.3, 0.06, 0, y, -D / 2, 'vidro');
    addBox(doc, g, M, M.glass, 0.06, FH - 0.3, D, -W / 2, y, 0, 'vidro');
    addBox(doc, g, M, M.glass, 0.06, FH - 0.3, D, W / 2, y, 0, 'vidro');
    for (let x = -W / 2; x <= W / 2; x += 2) {
      addBox(doc, g, M, M.graphite, 0.09, FH, 0.09, x, y, D / 2, 'montante');
      addBox(doc, g, M, M.graphite, 0.09, FH, 0.09, x, y, -D / 2, 'montante');
    }
    addBox(doc, g, M, M.white, W + 0.3, 0.22, D + 0.3, 0, f * FH + 0.05, 0, 'laje_fachada');
  }
  crownLogo(doc, g, M, 0, FLOORS * FH + 0.47, D / 2 + 0.2, 2.2, 0, 0.17);
  return g;
}

// ---------- animações ----------
function addTranslationAnim(doc, name, node, times, values) {
  // Uma animação por nome, com vários canais (antes: 7 animações "separar_andares"
  // de 1 canal cada — visualizadores tocavam só um canal e os andares não separavam).
  doc.__anims = doc.__anims || new Map();
  let anim = doc.__anims.get(name);
  if (!anim) { anim = doc.createAnimation(name); doc.__anims.set(name, anim); }
  const input = doc.createAccessor().setType('SCALAR').setArray(new Float32Array(times));
  const output = doc.createAccessor().setType('VEC3').setArray(new Float32Array(values.flat()));
  const sampler = doc.createAnimationSampler().setInput(input).setOutput(output).setInterpolation('LINEAR');
  const channel = doc.createAnimationChannel().setTargetNode(node).setTargetPath('translation').setSampler(sampler);
  anim.addSampler(sampler).addChannel(channel);
  return anim;
}

// ---------- montagem dos arquivos ----------
const outDir = join(root, 'repo/assets/building');
async function saveModule(name, builder) {
  const doc = new (await import('@gltf-transform/core')).Document();
  doc.createBuffer();
  const M = mats(doc);
  const scene = doc.createScene(name);
  scene.addChild(builder(doc, M));
  const bytes = await writeEmbedded(doc, join(outDir, `${name}.gltf`));
  console.log(`${name}.gltf: ${(bytes / 1024).toFixed(0)} KB`);
}

for (const dept of DEPTS) {
  await saveModule(`floor-0${dept.floor}`, (doc, M) => buildFloor(doc, M, dept));
}
await saveModule('building-base', buildBase);
await saveModule('building-facade', buildFacade);
await saveModule('building-roof', buildRoof);
await saveModule('elevator', buildElevator);
await saveModule('parking', buildParking);
await saveModule('landscape', buildLandscape);
await saveModule('reception', (doc, M) => {
  const g = doc.createNode('reception');
  addBox(doc, g, M, M.white, 4.2, 1.1, 0.9, 0, 0.55, 0, 'balcao_recepcao');
  addBox(doc, g, M, M.blue, 4.2, 0.12, 0.95, 0, 1.16, 0, 'balcao_tampo');
  addBox(doc, g, M, M.white, 5.2, 3.2, 0.12, 0, 1.6, -2.56, 'parede_logo_recepcao');
  crownLogo(doc, g, M, 0, 2.4, -2.4, 1.6);
  addScreen(doc, g, M, 1.8, 1.05, -4, 1.9, -2.4, 'screen_recepcao');
  sofa(doc, g, M, -3.4, 2.2, Math.PI); sofa(doc, g, M, 3.4, 2.2, Math.PI);
  plant(doc, g, M, -2.6, -1.4); plant(doc, g, M, 2.6, -1.4);
  return g;
});

// edifício completo com animações
{
  const { Document } = await import('@gltf-transform/core');
  const doc = new Document();
  doc.createBuffer();
  const M = mats(doc);
  const scene = doc.createScene('palacio-quant-ai-building');
  const rootNode = doc.createNode('palacio_quant_ai_building');
  scene.addChild(rootNode);
  rootNode.addChild(buildBase(doc, M));
  const floorNodes = [];
  DEPTS.forEach((dept, i) => {
    const f = buildFloor(doc, M, dept);
    f.setTranslation([0, i * FH, 0]);
    rootNode.addChild(f);
    floorNodes.push(f);
  });
  const roof = buildRoof(doc, M);
  roof.setTranslation([0, FLOORS * FH, 0]);
  rootNode.addChild(roof);
  const elev = buildElevator(doc, M);
  elev.setTranslation([W / 2 + 1.6, 0, 0]);
  rootNode.addChild(elev);
  const parking = buildParking(doc, M);
  parking.setTranslation([0, 0, 22]);
  rootNode.addChild(parking);
  rootNode.addChild(buildLandscape(doc, M));
  // animações
  const sepTimes = [0, 3], revTimes = [0, 3];
  floorNodes.forEach((f, i) => {
    addTranslationAnim(doc, 'separar_andares', f, sepTimes, [[0, i * FH, 0], [0, i * FH + i * 2.4, 0]]);
    addTranslationAnim(doc, 'reconstruir_edificio', f, revTimes, [[0, i * FH + i * 2.4, 0], [0, i * FH, 0]]);
  });
  addTranslationAnim(doc, 'separar_andares', roof, sepTimes, [[0, FLOORS * FH, 0], [0, FLOORS * FH + FLOORS * 2.4, 0]]);
  addTranslationAnim(doc, 'reconstruir_edificio', roof, revTimes, [[0, FLOORS * FH + FLOORS * 2.4, 0], [0, FLOORS * FH, 0]]);
  const cabin = doc.getRoot().listNodes().find((n) => n.getName() === 'elevator_cabin');
  addTranslationAnim(doc, 'elevador', cabin, [0, 4, 5, 9], [[0, 1.3, 0], [0, 18.3, 0], [0, 18.3, 0], [0, 1.3, 0]]);
  const doorL = doc.getRoot().listNodes().find((n) => n.getName() === 'porta_automatica_esq');
  const doorR = doc.getRoot().listNodes().find((n) => n.getName() === 'porta_automatica_dir');
  addTranslationAnim(doc, 'portas_automaticas', doorL, [0, 1, 2.5, 3.5], [[-0.56, 1.2, D / 2], [-1.6, 1.2, D / 2], [-1.6, 1.2, D / 2], [-0.56, 1.2, D / 2]]);
  addTranslationAnim(doc, 'portas_automaticas', doorR, [0, 1, 2.5, 3.5], [[0.56, 1.2, D / 2], [1.6, 1.2, D / 2], [1.6, 1.2, D / 2], [0.56, 1.2, D / 2]]);
  const carNode = doc.getRoot().listNodes().find((n) => n.getName() === 'veiculo');
  addTranslationAnim(doc, 'veiculo_estacionando', carNode, [0, 5], [[-14, 0, 3.2], [11.2, 0, 3.2]]);
  const bytes = await writeEmbedded(doc, join(outDir, 'building-completo.gltf'));
  console.log(`building-completo.gltf: ${(bytes / 1024).toFixed(0)} KB`);
}
console.log('Edifício gerado.');
