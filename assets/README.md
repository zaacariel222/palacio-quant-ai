# Ativos 3D do Escritório Virtual — PALÁCIO QUANT AI

Materiais tridimensionais do escritório virtual (branch `muse/3d-assets`), todos com licença comercial CC0, em formato glTF otimizado para Three.js / React Three Fiber.

## Estrutura

```
assets/
  characters/    personagem-base rigged + variações dos 24 funcionários
  animations/    clipes de escritório (UAL1/UAL2) + mapa evento→animação
  furniture/     mesas, cadeiras, computadores, monitores, decoração
  environment/   árvores, prédios comerciais e entorno
  vehicles/      carros, táxi, van, viatura
  textures/      (materiais por cor; texturas KTX2 dos avatares RPM)
```

## Comece por aqui

- **Licenças**: `LICENSES.md` — tudo CC0, com fontes oficiais.
- **Integração**: `INTEGRATION.md` — carregamento, clones, mixers e ligação com os eventos WebSocket.
- **Personagens realistas**: `REALISTIC_CHARACTERS.md` — Ready Player Me + Mixamo para o salto de realismo.
- **Otimização**: `OPTIMIZATION.md` — pipeline e orçamentos de desempenho.
- **Catálogo**: `manifest.json` — inventário completo com origem e licença por arquivo.
- **Variações**: `characters/variations.json` — os 24 funcionários.
- **Animações**: `animations/event-map.json` — comportamento por evento do escritório.

## Rebaixar os originais

`scripts/fetch-assets.sh` baixa os pacotes originais das fontes oficiais (Kenney e Quaternius). `scripts/build-assets.mjs` reproduz a otimização.
