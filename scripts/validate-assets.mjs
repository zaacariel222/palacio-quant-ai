// Valida todos os modelos .gltf da biblioteca: estrutura, buffers embutidos,
// skins, animações, contagem de triângulos e imagens.
import { readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { join, relative } from 'node:path';

const root = new URL('..', import.meta.url).pathname;
const assetsDir = join(root, 'repo/assets');

function listGltf(dir) {
  const out = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const p = join(dir, entry.name);
    if (entry.isDirectory()) out.push(...listGltf(p));
    else if (entry.name.endsWith('.gltf')) out.push(p);
  }
  return out;
}

const results = [];
for (const file of listGltf(assetsDir).sort()) {
  const rel = relative(join(root, 'repo'), file);
  const entry = { file: rel, bytes: statSync(file).size, ok: true, issues: [] };
  let gltf;
  try {
    gltf = JSON.parse(readFileSync(file, 'utf8'));
  } catch (e) {
    entry.ok = false; entry.issues.push(`JSON inválido: ${e.message}`);
    results.push(entry); continue;
  }
  // buffers embutidos
  (gltf.buffers || []).forEach((b, i) => {
    if (b.uri?.startsWith('data:')) {
      const b64 = b.uri.split(',')[1] || '';
      const decoded = Buffer.from(b64, 'base64').length;
      if (decoded !== b.byteLength) {
        entry.ok = false;
        entry.issues.push(`buffer ${i}: decodificado ${decoded} != byteLength ${b.byteLength}`);
      }
    } else if (b.uri) {
      entry.ok = false; entry.issues.push(`buffer ${i} externo não embutido: ${b.uri}`);
    }
  });
  // imagens embutidas
  (gltf.images || []).forEach((img, i) => {
    if (img.uri && !img.uri.startsWith('data:')) {
      entry.ok = false; entry.issues.push(`imagem ${i} externa: ${img.uri}`);
    }
  });
  // triângulos aproximados
  let tris = 0;
  for (const mesh of gltf.meshes || []) {
    for (const prim of mesh.primitives || []) {
      if (prim.indices !== undefined) tris += (gltf.accessors[prim.indices]?.count || 0) / 3;
      else if (prim.attributes?.POSITION !== undefined) tris += (gltf.accessors[prim.attributes.POSITION]?.count || 0) / 3;
    }
  }
  entry.meshes = (gltf.meshes || []).length;
  entry.triangles = Math.round(tris);
  entry.skins = (gltf.skins || []).length;
  entry.joints = (gltf.skins || []).reduce((n, s) => Math.max(n, s.joints?.length || 0), 0);
  entry.animations = (gltf.animations || []).map((a) => a.name);
  entry.images = (gltf.images || []).length;
  entry.materials = (gltf.materials || []).length;
  entry.draco = (gltf.extensionsUsed || []).includes('KHR_draco_mesh_compression');
  if (entry.meshes === 0 && entry.animations.length === 0) {
    entry.ok = false; entry.issues.push('sem meshes nem animações');
  }
  results.push(entry);
}

const summary = {
  total: results.length,
  valid: results.filter((r) => r.ok).length,
  invalid: results.filter((r) => !r.ok).map((r) => ({ file: r.file, issues: r.issues })),
  totalBytes: results.reduce((n, r) => n + r.bytes, 0),
  totalTriangles: results.reduce((n, r) => n + (r.triangles || 0), 0),
  assets: results,
};
writeFileSync(join(root, 'repo/assets/VALIDATION.json'), JSON.stringify(summary, null, 1));
console.log(`Modelos: ${summary.valid}/${summary.total} válidos`);
console.log(`Triângulos totais: ${summary.totalTriangles.toLocaleString('pt-BR')}`);
console.log(`Tamanho total: ${(summary.totalBytes / 1048576).toFixed(2)} MB`);
for (const bad of summary.invalid) console.log('INVÁLIDO:', bad.file, bad.issues.join('; '));
const heaviest = [...results].sort((a, b) => b.triangles - a.triangles).slice(0, 8);
console.log('Mais pesados (triângulos):');
for (const h of heaviest) console.log(`  ${h.file}: ${h.triangles.toLocaleString('pt-BR')} tris, ${(h.bytes / 1024).toFixed(0)} KB`);
