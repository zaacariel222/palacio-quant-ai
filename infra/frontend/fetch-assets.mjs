// Baixa os arquivos que o Lovable guarda fora do repositório (logotipo e modelos 3D do Muse).
// Cada src/**/*.asset.json aponta para /__l5e/assets-v1/...; o arquivo vai para <saída>/<mesmo caminho>,
// e o site hospedado no próprio servidor passa a entregá-lo sem depender do Lovable.
// Rode ANTES do build. Uso: node fetch-assets.mjs <pasta src> <pasta public do projeto> <origem, ex.: https://palacio-quant-ai.lovable.app>
import { mkdir, readdir, readFile, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";

const [src, out, origin] = process.argv.slice(2);
if (!src || !out || !/^https:\/\/[a-z0-9.-]+$/i.test(origin ?? "")) {
  console.error("uso: node fetch-assets.mjs <src> <saida> <https://origem>");
  process.exit(2);
}

async function* manifests(dir) {
  for (const entry of await readdir(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name);
    if (entry.isDirectory()) yield* manifests(path);
    else if (entry.name.endsWith(".asset.json")) yield path;
  }
}

let ok = 0;
const missing = [];
for await (const file of manifests(src)) {
  const { url, size } = JSON.parse(await readFile(file, "utf8"));
  // Só caminhos do armazenamento do Lovable, sem subir de pasta.
  if (typeof url !== "string" || !/^\/__l5e\/assets-v1\/[\w.\-/]+$/.test(url) || url.includes("..")) {
    missing.push(`${file}: endereço inesperado`);
    continue;
  }
  try {
    const reply = await fetch(origin + url, { signal: AbortSignal.timeout(60_000) });
    if (!reply.ok) throw new Error(`HTTP ${reply.status}`);
    const body = Buffer.from(await reply.arrayBuffer());
    if (typeof size === "number" && body.length !== size) throw new Error(`tamanho ${body.length}, esperado ${size}`);
    await mkdir(dirname(join(out, url)), { recursive: true });
    await writeFile(join(out, url), body);
    ok += 1;
  } catch (error) {
    missing.push(`${url}: ${error.message}`);
  }
}
console.log(`arquivos do Lovable copiados: ${ok}`);
// Sem eles o site funciona; só a imagem ou o modelo correspondente não aparece.
for (const line of missing) console.warn(`AVISO, não copiado: ${line}`);
