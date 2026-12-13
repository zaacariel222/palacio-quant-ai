# Prompt para o Lovable — importar os materiais 3D da PALÁCIO QUANT AI

Copie e cole o texto abaixo no Lovable:

---

Integre os materiais tridimensionais da biblioteca `muse/3d-assets` (repositório `zaacariel222/palacio-quant-ai`) ao escritório virtual 3D, seguindo o documento `LOVABLE_3D_INTEGRATION.md` que acompanha os arquivos. Requisitos:

1. Copie a pasta `assets/` para `public/assets/` e configure o carregamento com `useGLTF` + decodificador Draco (`useGLTF.setDecoderPath('https://www.gstatic.com/draco/versioned/decoders/1.5.7/')`). Os modelos são `.gltf` com buffers embutidos — não precisam de arquivos externos.

2. Substitua os funcionários atuais (personagens simples em código) pelos 24 funcionários reais descritos em `assets/characters/employees.json`: para cada um, carregue o `body_file`, clone com `SkeletonUtils.clone`, anexe o `hair_file` ao osso da cabeça, aplique o `skin_tone` ao material da pele e as cores do departamento, e posicione o funcionário na mesa `home.desk` da zona `home.zone` no andar `home.floor`. Cada funcionário deve ser visualmente único.

3. Carregue as animações de `assets/animations/ual1-office.gltf` e `ual2-office.gltf` em um `AnimationMixer` por funcionário (o rig é compartilhado). Conecte os eventos WebSocket já existentes às animações usando `assets/animations/event-map.json`: por exemplo, `meeting_started` faz os participantes se levantarem e caminharem até a sala de reuniões; `decision_created` faz o MAGNUS se levantar com o tablet; `system_halted` faz todos pararem em pé.

4. Implemente o deslocamento entre departamentos conforme `assets/animations/navigation.json`: rotas por waypoints (mesa → corredor → elevador → destino), velocidade de caminhada de 1,3 m/s com `Walk_Formal_Loop`, espera no elevador com `Idle_FoldArms_Loop`, crossfade de 0,3 s entre animações e desvio simples para não atravessar colegas.

5. Mobiliário e cenário: use os modelos de `assets/furniture/` (mesas, cadeiras de escritório, monitores, teclados, laptops, sofás, plantas) nas estações de trabalho, `assets/environment/` para o entorno (árvores e prédios) e `assets/vehicles/` na rua/garagem. Reutilize geometrias com instancing para manter as draw calls abaixo de 300.

6. Desempenho: em telas pequenas ou dispositivos móveis, carregue as versões `assets/characters/lod/*-lod1.gltf` e os prédios `low-detail-*`, limite o pixel ratio a 2 e desative sombras dinâmicas. Faça preload dos modelos principais.

7. Não altere nenhuma lógica financeira, eventos ou APIs — apenas a camada visual. Todos os modelos são CC0 (uso comercial livre), conforme `assets/LICENSES.md`.

Ao terminar, confirme: os 24 funcionários aparecem com identidades distintas, as animações respondem aos eventos, o deslocamento entre departamentos funciona e a taxa de quadros está estável no computador e no celular.

---
