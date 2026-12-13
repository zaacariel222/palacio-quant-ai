# Licenças dos Materiais 3D

Todos os modelos versionados nesta branch são **CC0 1.0 Universal** (domínio público): uso comercial permitido, modificação e redistribuição permitidas, atribuição opcional. Os arquivos de licença originais acompanham os pacotes.

| Material | Autor | Fonte oficial | Licença |
|---|---|---|---|
| Furniture Kit 2.0 (mesas, cadeiras, computadores, decoração) | Kenney | https://kenney.nl/assets/furniture-kit | CC0 1.0 |
| Nature Kit (árvores e ambiente) | Kenney | https://kenney.nl/assets/nature-kit | CC0 1.0 |
| Car Kit (veículos) | Kenney | https://kenney.nl/assets/car-kit | CC0 1.0 |
| City Kit Commercial (prédios) | Kenney | https://kenney.nl/assets/city-kit-commercial | CC0 1.0 |
| Universal Animation Library 1 e 2 (animações + manequim) | Quaternius | https://quaternius.itch.io/universal-animation-library | CC0 1.0 |
| Universal Base Characters (corpos e cabelos) | Quaternius | https://quaternius.itch.io/universal-base-characters | CC0 1.0 |

## Materiais referenciados, não redistribuídos

- **Mixamo (Adobe)**: animações complementares (digitar, apontar, apresentar). A licença da Mixamo permite uso em projetos comerciais, mas **não** a redistribuição dos arquivos brutos; por isso os clipes não são versionados aqui. Instruções de download e retargeting em `REALISTIC_CHARACTERS.md`.
- **Ready Player Me**: avatares realistas gerados por API/criador. Os avatares são gerados na conta da Palácio Digital e baixados como GLB; os termos comerciais da Ready Player Me se aplicam. Configurações dos 24 avatares em `REALISTIC_CHARACTERS.md`.

## Formato dos arquivos versionados

Os modelos são `.gltf` (JSON) com buffers e imagens embutidos em data URI, comprimidos com Draco e quantização — carregáveis diretamente pelo `GLTFLoader` do Three.js. Os GLBs originais podem ser rebaixados das fontes oficiais com `scripts/fetch-assets.sh`.
