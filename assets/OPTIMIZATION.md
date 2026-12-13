# Otimização dos Ativos

Pipeline em `scripts/build-assets.mjs` (Node + glTF-Transform):

1. **Curadoria**: apenas modelos relevantes ao escritório (60 arquivos de ~560 dos pacotes originais).
2. **Dedup + prune**: remove acessórios duplicados e nós/materiais mortos.
3. **Resample**: reduz keyframes redundantes das animações.
4. **Weld + quantize**: soldagem de vértices e quantização de atributos (`KHR_mesh_quantization`).
5. **Draco**: compressão de geometria (`KHR_draco_mesh_compression`).
6. **Embutimento**: buffers e imagens em data URI no JSON — um arquivo por modelo, sem dependências externas, versionável sem Git LFS.

## Resultados

| Conjunto | Original | Otimizado |
|---|---|---|
| UAL1 (43 clipes) | 7,6 MB | 0,86 MB (12 clipes de escritório) |
| UAL2 (43 clipes) | 8,1 MB | 0,38 MB (4 clipes de escritório) |
| Manequim universal | (parte do UAL1) | 0,12 MB |
| Mobiliário + ambiente + veículos (57 modelos) | ~20 MB (pacotes) | ~2,4 MB |
| **Total** | | **~3,8 MB** |

## Níveis de detalhe (LOD)

- Prédios: variantes `low-detail-building-*` incluídas para o entorno distante.
- Personagens: rig único; para andares fora de foco, pausar o mixer e reduzir a taxa de atualização das animações.
- Texturas: os modelos Kenney usam materiais sem textura (cores); os avatares RPM devem usar atlas 1024 com KTX2 (ver `REALISTIC_CHARACTERS.md`).

## Materiais compartilhados

Os modelos Kenney de um mesmo pacote compartilham paleta e materiais; no frontend, reutilize as instâncias de material entre clones e aplique as 6 paletas de departamento de `characters/variations.json` aos personagens.
