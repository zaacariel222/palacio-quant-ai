// Funde os clipes UAL nos corpos UBC (canais remapeados por nome de osso),
// gerando body-male-anim.gltf e body-female-anim.gltf com animações embutidas.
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

const ualDocs = [
  await io.read(join(root, 'repo/assets/animations/ual1-office.gltf')),
  await io.read(join(root, 'repo/assets/animations/ual2-office.gltf')),
];

for (const bodyName of ['body-male', 'body-female']) {
  const doc = await io.read(join(root, 'repo/assets/characters', `${bodyName}.gltf`));
  const bodyNodes = new Map(doc.getRoot().listNodes().map((n) => [n.getName(), n]));
  let merged = 0, skipped = 0;
  for (const ual of ualDocs) {
    for (const anim of ual.getRoot().listAnimations()) {
      const newAnim = doc.createAnimation(anim.getName());
      for (const channel of anim.listChannels()) {
        const targetName = channel.getTargetNode()?.getName();
        const target = bodyNodes.get(targetName);
        if (!target) { skipped++; continue; }
        const sampler = channel.getSampler();
        const input = sampler.getInput(), output = sampler.getOutput();
        const newInput = doc.createAccessor().setType(input.getType()).setArray(input.getArray().slice());
        const newOutput = doc.createAccessor().setType(output.getType()).setArray(output.getArray().slice());
        const newSampler = doc.createAnimationSampler()
          .setInput(newInput).setOutput(newOutput).setInterpolation(sampler.getInterpolation());
        const newChannel = doc.createAnimationChannel()
          .setTargetNode(target).setTargetPath(channel.getTargetPath()).setSampler(newSampler);
        newAnim.addSampler(newSampler).addChannel(newChannel);
        merged++;
      }
    }
  }
  await doc.transform(quantize(), draco());
  const bytes = await writeEmbedded(doc, join(root, 'repo/assets/characters', `${bodyName}-anim.gltf`));
  console.log(`${bodyName}-anim.gltf: ${(bytes / 1024).toFixed(0)} KB, canais fundidos: ${merged}, ignorados: ${skipped}`);
}
