# Integração 3D para o Claude Code — PALÁCIO QUANT AI 4.0

Materiais tridimensionais premium na branch `muse/3d-assets` do repositório
`zaacariel222/palacio-quant-ai`. Nenhum arquivo de backend/frontend foi alterado.

## O que integrar

1. **Edifício**: `assets/building/building-completo.gltf` (montado, com animações)
   ou os módulos `floor-01..06`, `building-roof`, `elevator`, `parking`,
   `landscape` para controle fino. Coordenadas e origens em
   `assets/building/BUILDING.md`.
2. **Funcionários vestidos**: `assets/characters/outfits/*.gltf` (corpo + roupas +
   acessórios + 16 animações corporativas). Mapa agente→arquivo em
   `assets/characters/employees.json` (campo `outfit_file`), incluindo a
   recepcionista adicional (campo `receptionist`).
3. **Telas dinâmicas**: nós `screen_<agente>` e telões listados em `BUILDING.md`.
   Aplique `CanvasTexture` ou render target no material da superfície nomeada;
   UV já é 0–1 e a superfície é um plano independente.

## Exemplo (React Three Fiber)

```tsx
const { scene, animations, nodes } = useGLTF('/assets/building/building-completo.gltf', true)
const { actions } = useAnimations(animations, scene)
// separar andares:
actions['separar_andares']?.reset().setLoop(THREE.LoopOnce).play()
// textura dinâmica numa tela:
const tex = new THREE.CanvasTexture(canvas)
nodes['screen_magnus'].material = new THREE.MeshBasicMaterial({ map: tex })
```

- Draco: configure `useGLTF(url, true)` ou `DRACOLoader` com decoder 1.5.7.
- Funcionários: clone com `SkeletonUtils.clone`; cabelo via `hair_file` remontado
  sobre os ossos do corpo (mesmos nomes de osso) — ver `preview/building.html`.
- Posições das estações de trabalho por andar estão em `BUILDING.md` e no código
  da prévia (`WS` + `DEPT_FLOOR`).
- Eventos WebSocket → animações: `assets/animations/event-map.json` (funcionários)
  e animações do edifício (`separar_andares`, `elevador`, `portas_automaticas`).

## Prévia de referência

`preview/building.html` — edifício interativo com separação de andares, tour
virtual, foco por departamento e funcionários trabalhando. Serve como referência
de integração completa (carregamento, clones, animações, câmera).

## Desempenho e licenças

- Edifício completo: ≈ 2,7 MB (Draco), ~35 mil triângulos.
- Funcionário vestido: ≈ 1,5 MB, ~23 mil triângulos; 25 pessoas ≈ 575 mil
  triângulos — use LOD/culling por andar em celulares.
- Licenças: corpos/cabelos/mobiliário Quaternius e Kenney **CC0**; edifício,
  roupas e texturas gerados proceduralmente pela Palácio Digital (uso comercial
  livre). Detalhes em `assets/LICENSES.md` e `assets/manifest.json`.
