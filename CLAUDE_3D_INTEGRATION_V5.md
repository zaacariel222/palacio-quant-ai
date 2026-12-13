# PALÁCIO QUANT AI — Integração 3D v5 (para o Claude Code)

Branch: `muse/3d-assets` · Repositório: `zaacariel222/palacio-quant-ai`
Escopo: materiais tridimensionais e audiovisuais. Não altera backend, API nem a
`main`. Todos os ativos são CC0 ou gerados proceduralmente pela Palácio
Digital (ver `assets/LICENSES.md`). Ambiente sempre de **simulação**.

## 1. O que mudou na v5

- **Figurinos corrigidos** (`assets/characters/outfits/*.gltf`, 10 arquivos):
  cascas de roupa desquantizadas e acessórios no espaço bind correto. Cada
  arquivo já contém corpo + roupas + acessórios + 16 animações (caminhar,
  sentar, levantar, conversar, interagir, acenar, aguardar). Arquétipos:
  `executivo-m/f`, `magnus` (terno azul-marinho, gravata, relógio dourado),
  `analista-m/f` (óculos, crachá, headset), `cientista-m/f` (polo/jaqueta +
  tablet), `risco-m/f` (uniforme grafite, crachá, tablet), `recepcionista`
  (vestido azul-marinho, crachá, headset — personagem adicional, fora dos
  24 agentes).
- **Edifício corrigido** (`assets/building/`): rotações válidas (quaternions
  Euler XYZ), animação `separar_andares` única com 7 canais, logotipo
  assentado na platibanda. Módulos: `building-base`, `building-facade`,
  `building-roof`, `floor-01..06`, `elevator`, `reception`, `parking`,
  `landscape` e o montado `building-completo.gltf` (animações:
  `separar_andares`, `reconstruir_edificio`, `portas_automaticas`, `elevador`,
  `veiculo_estacionando`).
- Validação: 106/106 modelos válidos (`assets/VALIDATION.json`); desempenho em
  `assets/PERFORMANCE.md`; manifesto em `assets/manifest.json`.

## 2. Coordenadas e escala

- Origem no centro do edifício, nível do solo; frente voltada para +Z.
- Planta 24 × 16 m; pé-direito 3,4 m; 6 andares (≈20,4 m + cobertura).
- Cada `floor-0N.gltf` é um módulo independente: posicione o andar N em
  `y = (N-1) * 3.4`. Para separar, anime `y` de cada andar com deslocamento
  crescente (ex.: andar N sobe `(N-1) * 2.2` m extras), como na prévia.
- Departamentos por andar: 1 Inteligência de Mercado (+ recepção),
  2 Análise Técnica, 3 Inteligência Quantitativa (+ sala de servidores),
  4 Proteção Patrimonial, 5 Conselho Executivo (+ sala de reunião),
  6 Execução e Auditoria (+ cafeteria/descanso).

## 3. Carregamento (Three.js / React Three Fiber)

- Formato `.gltf` com buffers e imagens embutidos (data URI) e compressão
  Draco. Configure `DRACOLoader` (decoder oficial) e `useGLTF` normalmente;
  não há arquivos externos para resolver.
- Funcionários: leia `assets/characters/employees.json` (24 agentes +
  `receptionist`). Para cada pessoa: carregue `outfit_file`, clone com
  `SkeletonUtils.clone`, aplique `skin_tone` ao material do corpo, carregue
  `hair_file` e remonte o cabelo sobre os ossos do corpo por nome
  (`new THREE.Skeleton(bones, hairSkeleton.boneInverses)`), tingindo com a
  cor indicada. Posicione em `desk` (x, z, andar → y do andar).
- Animações: cada figurino traz os clipes embutidos. Use um `AnimationMixer`
  por personagem (ou compartilhe por clipe) e crossfade entre estados.
  Mapa evento WebSocket → animação em `assets/animations/event-map.json`;
  navegação entre departamentos (rotas mesa→corredor→elevador→destino,
  velocidade 1,3 m/s, máquina de estados) em
  `assets/animations/navigation.json`.
- Clipes de digitar/apontar/apresentar: fallbacks UAL já mapeados
  (`Sitting_Idle_Loop`, `Interact`, `Idle_Talking_Loop`); suplemento Mixamo
  documentado em `assets/REALISTIC_CHARACTERS.md` (exige conta Adobe; não
  redistribuído).

## 4. Telas dinâmicas (dados reais do backend)

Superfícies independentes nomeadas, sem gráficos fictícios gravados:

- Por agente: `screen_atlas`, `screen_oracle`, `screen_pulse`,
  `screen_leviathan`, `screen_macro`, `screen_vision`, `screen_trend`,
  `screen_volume`, `screen_flow`, `screen_levels`, `screen_einstein`,
  `screen_chronos`, `screen_multiverse`, `screen_neural`, `screen_guardian`,
  `screen_capital`, `screen_shield`, `screen_sentinel`, `screen_supervisor`,
  `screen_challenger`, `screen_strategist`, `screen_magnus`,
  `screen_executor`, `screen_auditor`.
- Por espaço: `screen_dept01..06`, `screen_meeting`, `screen_recepcao`,
  `screen_lobby`, `screen_descanso`.

Uso: localize a malha pelo nome (`scene.getObjectByName('screen_magnus')`) e
substitua o material por um `CanvasTexture`/`VideoTexture` alimentado pelos
eventos reais (preços, decisões, risco). Mantenha o aviso de simulação nas
telas que exibirem carteira ou resultados.

## 5. Prévias de referência

- `preview/building.html`: edifício completo com os 25 personagens — girar,
  aproximar, separar/reconstruir andares, elevador, portas, veículo, voo por
  departamento e tour virtual. Use como referência de câmera, iluminação
  (ACES, sombras PCFSoft) e posicionamento das estações (`WS`/`DEPT_FLOOR`).
- `preview/index.html`: escritório aberto com os 24 funcionários e os
  estados Trabalhar / Reunião / Retornar / Parada geral.

## 6. Desempenho

- Edifício completo: 2,76 MB. Funcionário vestido: ≈1,5 MB e ≈22–23 mil
  triângulos; cena com 25 pessoas ≈575 mil triângulos. Recomendações: culling
  por andar, LOD1 em celulares (`assets/characters/lod/`, ~8 mil triângulos),
  mapa de sombras único 2048, limitar sombras dinâmicas aos andares visíveis.
- Texturas PBR de 512 px embutidas só nos módulos que as usam.

## 7. Regras de uso

- Identificar sempre o ambiente como **simulação**; nunca apresentar lucros
  fictícios nem prometer rentabilidade.
- Não duplicar personagens; manter as identidades de `employees.json`.
- Nenhum serviço pago é necessário para usar estes materiais.
