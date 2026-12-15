# PALÁCIO QUANT AI — Secret Island V5.0

Guia de integração para o Claude Code. Branch: `muse/secret-island-v5`
(criada a partir de `muse/3d-assets`). Não altera `main`, backend, VPS,
autenticação, banco de dados nem o sistema financeiro. Ambiente de
**simulação**: nenhum dado, operação ou resultado financeiro é inventado.

## O que foi construído

- `preview/secret-island.html` + `preview/secret-island.js` — experiência
  tridimensional navegável e independente (Three.js, renderização no
  dispositivo do usuário).
- Ilha tropical procedural: oceano com shader de ondas/reflexos/espuma,
  relevo com montanhas, praia de areia branca, cachoeira e lagoa, rochas,
  ~950 árvores e ~250 palmeiras com **instancing** e vento, pássaros,
  nuvens, via principal em anel, trilhas, marina com iate executivo e
  heliponto com helicóptero (ciclo de voo periódico).
- Edifício existente reaproveitado (`assets/building/building-completo.gltf`):
  seis andares e departamentos preservados, fachada de vidro com reflexos,
  marquise, logotipo iluminado, jardins verticais, cobertura com piscina de
  borda infinita, praça de mármore com fonte e escultura dourada, entrada de
  garagem subterrânea com cancela, elevador panorâmico e portas automáticas
  (animações do modelo), separação manual dos andares.
- 24 funcionários + recepcionista dos figurinos existentes, com identidades
  de `assets/characters/employees.json`, tons de pele, cabelos, respiração
  sutil, digitação/conversa sentados, caminhadas pelo corredor do andar,
  reunião executiva no 5º andar (MAGNUS preside) e visitante que desembarca
  na abertura. Rótulos de nome opcionais.
- Frota executiva dos modelos existentes (superesportivos, sedãs, SUVs) com
  pintura metálica, rodas girando, suspensão com balanço, faróis/lanternas
  funcionais (acesos à noite, com feixe), setas em curva e circulação
  contínua pela via da ilha sem colisões entre si (espaçamento fixo no anel).
- Abertura cinematográfica de ~54 s em tempo real: sobrevoo do oceano,
  aproximação, travessia da vegetação, revelação do edifício, chegada do
  veículo, entrada pela recepção, subida junto ao elevador panorâmico,
  departamentos, cobertura e transição para o controle do usuário.
  Botão **Pular introdução** sempre visível durante a sequência.
- Ciclo dia/noite pelo **horário de Brasília** (automático) ou manual
  (dia / pôr do sol / noite): céu em shader, sol e lua, estrelas, iluminação
  interna por andar, postes, logotipo e faróis. Chuva opcional e som
  ambiente sintetizado (oceano, vento, pássaros) com controle de volume —
  nenhum arquivo de áudio externo.

## Como executar a prévia

Sirva a raiz do repositório por HTTP (os modelos são carregados por caminho
relativo) e abra a página:

```bash
python3 -m http.server 8000
# http://localhost:8000/preview/secret-island.html
```

Parâmetros de URL:

| Parâmetro | Efeito |
|---|---|
| `?intro=0` | pula a abertura e entra direto na sede |
| `?qualidade=baixa\|media\|alta\|ultra` | fixa a qualidade (padrão: automática adaptativa) |
| `?hora=21.6` | fixa a hora do ciclo dia/noite |
| `?captura=ilha\|ilha-noite\|andar-1..6\|marina\|heliponto\|cobertura\|veiculos\|funcionarios` | vista pronta para captura de tela |
| `?benchmark=12` | mede FPS real por 12 s e exibe o JSON |
| `?ws=wss://...` | conecta aos eventos WebSocket do backend |

O botão **Capturar vista** baixa um PNG da vista atual (dia/noite no nome).

## Integração com o backend (Claude Code)

A página expõe `window.PalacioQuantAI`:

```js
PalacioQuantAI.connectWebSocket('wss://seu-backend/ws') // eventos ao vivo
PalacioQuantAI.handleEvent({ type: 'agent_analyzing', agent_id: '01_atlas' })
PalacioQuantAI.setScreen('screen_magnus', ['MAGNUS', 'texto vindo do backend'])
PalacioQuantAI.setScreen('screen_dept03', canvasElement) // ou THREE.Texture
PalacioQuantAI.goFloor(5)
PalacioQuantAI.toggleMeeting()
PalacioQuantAI.setHour(21.6)      // ou deixe o automático (Brasília)
PalacioQuantAI.setQuality('alta') // baixa | media | alta | ultra | auto
PalacioQuantAI.runBenchmark(12)
PalacioQuantAI.flyTo(posicao, alvo, duracaoSegundos)
PalacioQuantAI.views            // ilha | sede | marina | heliponto | cobertura | veiculos | funcionarios
PalacioQuantAI.setSeparation(0.55) // 0 = edifício montado, 1 = andares separados
PalacioQuantAI.stepFrame(1 / 24)   // avanço determinístico (captura quadro a quadro)
PalacioQuantAI.resume()            // volta ao relógio normal
```

- Eventos aceitos (mesmo vocabulário de `assets/animations/event-map.json`):
  `agent_started`, `agent_analyzing`, `agent_completed`, `agent_error`,
  `decision_created`, `market_updated`, `portfolio_updated`, `risk_approved`,
  `risk_rejected`, `simulation_order_created`, `simulation_order_closed`,
  `meeting_started`, `meeting_completed`, `system_halted`.
  Cada evento apenas dispara a animação correspondente do funcionário
  (`agent_id` ou `agent`); sem evento, só há comportamento ambiente
  (digitar, conversar, caminhar) — nunca operações fictícias.
- Telas: todas as superfícies `screen_*` do edifício recebem um painel
  "Aguardando dados do backend · SIMULAÇÃO". Para dados reais, use
  `setScreen` com texto, `<canvas>` ou `THREE.Texture` alimentados pelos
  eventos verdadeiros. Mantenha o aviso de simulação.
- Em React Three Fiber, monte o mesmo grafo: carregue
  `building-completo.gltf` com `useGLTF` + `DRACOLoader`, clone os
  figurinos com `SkeletonUtils.clone` e replique as funções de
  `secret-island.js` (ilha/oceano são geometria e shaders procedurais,
  sem dependências além do Three.js).

## Passe de realismo

- HDRI e texturas reais CC0 do Poly Haven, carregados progressivamente
  do CDN oficial (com fallback procedural se a rede falhar): HDRI
  `syferfontein_18d_clear_puresky` para reflexos/iluminação ambiente e
  texturas `marble_01`, `asphalt_02`, `oak_wood_planks`, `bark_brown_01`
  e `leafy_grass` (relevo do terreno), todas CC0.
- Pós-processamento cinematográfico nas qualidades média/alta/ultra:
  bloom (logotipo, luminárias, sol), vinheta e gradação de cor.
- Texturas procedurais geradas em canvas (sem arquivos externos): detalhe
  do terreno e das copas, asfalto, mármore com veios, madeira do deck e do
  píer, casca das árvores e palmeiras.
- Árvores detalhadas: troncos com galhos e raízes, copas de sete cachos
  irregulares de folhagem alfa em camadas (profundidade, luz no topo e
  variação de tom por árvore), palmeiras com folíolos finos e cocos, e
  sub-bosque com arbustos e milhares de tufos de grama balançando.
- Frota procedural detalhada substituindo os modelos low-poly: esportivo,
  sedã e SUV com carroceria extrudada, cabine de vidro com pilares, rodas
  com raios, grade, espelhos, maçanetas, escapamento e aerofólio/rack. oceano com normais de detalhe em três escalas e brilho solar,
  perspectiva aérea no horizonte, pintura automotiva com clearcoat e
  vidro com reflexo reforçado.

## Desempenho

- Qualidades baixa/média/alta/ultra + modo automático adaptativo por FPS
  (pixel ratio, sombras, densidade de vegetação instanciada, sombras dos
  personagens). Meta: 60 FPS no computador e 30 FPS no celular.
- Instancing em árvores, palmeiras, rochas, jardins verticais e faixas da
  via; frustum culling do Three.js; um único mapa de sombras; renderização
  100% no cliente (a VPS dos agentes não é usada).
- Benchmark real embutido: `?benchmark=12` ou botão via API. O resultado
  (FPS médio, frame p95, draw calls, triângulos) é exibido em JSON e fica em
  `window.__palacioBenchmark`. Rode no aparelho-alvo para o número oficial.
- Os `.gltf` existentes já usam Draco. KTX2/Meshopt exigiriam recodificar
  os modelos da branch de ativos — fica como etapa opcional do pipeline de
  assets, sem impacto nesta prévia.

## Capturas e vídeo de 60 segundos

Roteiro e URLs prontas em `preview/secret-island-captures.md`
(seis andares, ilha dia/noite, veículos, funcionários, marina, heliponto).
As capturas reais e o vídeo de 60 s foram gerados executando esta prévia
(Chrome headless) e entregues ao Oliver no chat: arquivos binários
(JPG/MP4) não sobem pelo conector do GitHub usado nesta entrega, então
não estão na branch. Para regenerar, use as vistas `?captura=...` e a
abertura (54 s) seguida de 6 s de órbita; `stepFrame` permite captura
quadro a quadro determinística em máquinas sem GPU.

## Licenças

Somente recursos gratuitos: modelos CC0 já presentes na branch
`muse/3d-assets` (ver `assets/LICENSES.md`), geometria/shaders/som
procedurais gerados neste código e Three.js (MIT) via CDN.
