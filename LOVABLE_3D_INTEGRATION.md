# Integração 3D — PALÁCIO QUANT AI (guia para o Lovable)

Este documento explica como importar os materiais tridimensionais da branch `muse/3d-assets` do repositório `zaacariel222/palacio-quant-ai` na plataforma 3D (React Three Fiber). Os materiais vivem no repositório do backend apenas como biblioteca de ativos; a plataforma os consome como arquivos estáticos.

## 1. O que existe

- `assets/characters/` — corpos rigged masculino/feminino (CC0), 8 cabelos, sobrancelhas, manequim universal, `employees.json` (identidade dos 24 funcionários) e `lod/` (versões leves para celular).
- `assets/animations/` — `ual1-office.gltf` e `ual2-office.gltf` (clipes corporativos), `event-map.json` (evento WebSocket → animação) e `navigation.json` (rotas entre departamentos + máquina de estados).
- `assets/furniture/`, `assets/environment/`, `assets/vehicles/` — mobiliário, árvores/prédios (com LOD) e veículos, todos CC0.
- `assets/manifest.json` — catálogo completo com origem, licença e tamanho de cada arquivo.
- `assets/VALIDATION.json` — relatório de validação (80/80 modelos válidos).
- `preview/index.html` — prévia interativa autossuficiente (Three.js puro) para testar modelos e animações.

Formato: `.gltf` JSON com buffers e texturas embutidos (data URI), compressão Draco e quantização. Carregam direto com `GLTFLoader` + `DRACOLoader`, sem arquivos externos.

## 2. Instalação no projeto

1. Copie a pasta `assets/` para `public/assets/` do projeto Lovable (ou sirva via CDN).
2. Instale as dependências: `three`, `@react-three/fiber`, `@react-three/drei`.
3. Configure o decodificador Draco uma única vez (CDN do Google ou cópia local em `public/draco/`).

```tsx
import { useGLTF } from '@react-three/drei'
useGLTF.setDecoderPath('https://www.gstatic.com/draco/versioned/decoders/1.5.7/')
```

## 3. Funcionários (24 agentes)

Leia `assets/characters/employees.json`. Para cada funcionário:

- Carregue `body_file` (ou `body_lod1` em celular) e clone com `SkeletonUtils.clone` — nunca reutilize a mesma instância de cena.
- Anexe `hair_file` ao osso da cabeça (`head`/`Head` no esqueleto) e aplique `skin_tone` ao material da pele; as cores de roupa vêm das paletas por departamento em `variations.json`.
- Crie um `AnimationMixer` por funcionário e registre as ações dos dois arquivos de animação (o rig é o mesmo “universal” em corpos e clipes).
- Posicione na mesa indicada em `home.desk` / `home.zone` / `home.floor`.

```tsx
import * as SkeletonUtils from 'three/examples/jsm/utils/SkeletonUtils.js'
const { scene } = useGLTF(employee.body_file)
const clone = useMemo(() => SkeletonUtils.clone(scene), [scene])
```

## 4. Animações e eventos

`assets/animations/event-map.json` liga cada evento da central WebSocket (`agent_started`, `meeting_started`, `decision_created`, `risk_rejected`, `system_halted` etc.) a uma sequência de clipes. `navigation.json` define a máquina de estados (trabalhando sentado → levantando → caminhando → reunião → retorno) e as rotas entre departamentos (mesa → corredor → elevador → destino). Use crossfade de 0,3 s entre clipes (`action.crossFadeTo`).

Clipes disponíveis: `Walk_Formal_Loop`, `Walk_Carry_Loop`, `Idle_Loop`, `Idle_Talking_Loop`, `Idle_FoldArms_Loop`, `Idle_TalkingPhone_Loop`, `Sitting_Enter`, `Sitting_Exit`, `Sitting_Idle_Loop`, `Sitting_Talking_Loop`, `Interact`, `Yes`.

## 5. Desempenho (computador e celular)

- Desktop: corpos completos (~15 mil triângulos). 24 funcionários ≈ 360 mil triângulos + cenário — confortável.
- Celular: use `assets/characters/lod/*-lod1.gltf` (~8 mil triângulos, texturas 512) e os prédios `low-detail-*`. Reduza o pixel ratio para no máximo 2 e desligue sombras dinâmicas em aparelhos fracos.
- Reutilize geometrias e materiais entre clones (o clone do esqueleto já compartilha geometria). Faça `useGLTF.preload` dos arquivos principais.
- Mantenha draw calls abaixo de ~300: mobiliário repetido deve usar `InstancedMesh` quando possível.

## 6. Licenças

Todos os modelos da biblioteca são **CC0 1.0** (domínio público, uso comercial livre), de Kenney e Quaternius — detalhes e fontes em `assets/LICENSES.md`. Nenhum serviço pago é necessário para usar estes materiais.

## 7. Checklist de integração

- [ ] `assets/` copiada para `public/assets/`
- [ ] Draco configurado; modelos carregam sem erro no console
- [ ] 24 funcionários renderizados a partir de `employees.json`, cada um em sua mesa
- [ ] Animações respondem aos eventos WebSocket conforme `event-map.json`
- [ ] Deslocamento entre departamentos seguindo `navigation.json`
- [ ] LOD1 ativo em telas pequenas; FPS estável em celular intermediário
