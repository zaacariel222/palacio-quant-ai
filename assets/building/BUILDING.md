# PALÁCIO QUANT AI 4.0 — Edifício Corporativo Modular

Sede empresarial tecnológica de seis andares, modelada proceduralmente (materiais PBR,
texturas geradas localmente, sem custo de licenciamento — ver `assets/LICENSES.md`).
Qualidade de maquete arquitetônica: fachada de vidro panorâmico, estrutura metálica
grafite, lajes brancas, elevador panorâmico, portas automáticas, recepção, cobertura
com logotipo 3D da Palácio Digital, estacionamento, jardins, palmeiras e calçadas.
Sem prédios vizinhos.

## Sistema de coordenadas e escala

- Unidades em **metros**, eixo **Y para cima**, origem no **centro do edifício ao nível do solo**.
- Planta: **24 m (X) × 16 m (Z)**; pé-direito de **3,4 m** por andar; altura total ≈ 20,4 m + cobertura.
- Frente do edifício voltada para **+Z** (portas automáticas e recepção em +Z).
- Cada `floor-0N` tem origem no **centro da sua laje (y=0 = topo da laje do andar)**;
  para montar o edifício, posicione `floor-0N` em `y = (N-1) × 3,4`.
- `building-roof` em `y = 20,4`; `elevator` encostado na lateral +X (`x = 13,6`);
  `parking` em `z = 22` (frente); `landscape` centrado na origem (gramado 70×46 m).

## Arquivos

| Arquivo | Conteúdo |
|---|---|
| `building-completo.gltf` | Edifício montado com todas as animações (recomendado para a plataforma) |
| `building-base.gltf` | Base e fundação |
| `building-facade.gltf` | Fachada de vidro completa com esquadrias e logotipo |
| `building-roof.gltf` | Cobertura, platibanda, claraboia, ar-condicionado, logotipo |
| `floor-01.gltf` … `floor-06.gltf` | Andares independentes mobiliados (separáveis) |
| `elevator.gltf` | Shaft de vidro + cabine (`elevator_cabin`) |
| `reception.gltf` | Conjunto da recepção (balcão, logotipo, telas, sofás) |
| `parking.gltf` | Estacionamento com vagas e veículos |
| `landscape.gltf` | Gramado, calçadas, palmeiras, cercas vivas, postes |

## Departamentos por andar

1. Recepção e Inteligência de Mercado — balcão, portas automáticas, sofás, `screen_recepcao`, `screen_lobby`
2. Análise Técnica
3. Inteligência Quantitativa — sala de servidores com racks e LEDs
4. Proteção Patrimonial
5. Conselho Executivo — sala de reunião de vidro, `screen_meeting`
6. Execução e Auditoria — cafeteria e sala de descanso, `screen_descanso`

Todos os andares têm: piso texturizado (mármore/carpete/madeira), paredes de vidro,
luminárias LED, estações de trabalho com monitor/teclado/cadeira ergonômica, banheiro
e telão do departamento (`screen_dept01` … `screen_dept06`).

## Telas dinâmicas (superfícies nomeadas)

Cada tela é um nó independente com UV 0–1, pronto para receber textura dinâmica do
frontend (CanvasTexture/WebGL render target). **Nenhum gráfico fictício está gravado
nas texturas** — o material `TelaDinamica` é apenas um fundo azul escuro emissivo.

Monitores por agente: `screen_atlas`, `screen_oracle`, `screen_pulse`,
`screen_leviathan`, `screen_macro`, `screen_vision`, `screen_trend`, `screen_volume`,
`screen_flow`, `screen_levels`, `screen_einstein`, `screen_chronos`,
`screen_multiverse`, `screen_neural`, `screen_guardian`, `screen_capital`,
`screen_shield`, `screen_sentinel`, `screen_supervisor`, `screen_challenger`,
`screen_strategist`, `screen_magnus`, `screen_executor`, `screen_auditor`.
Telões: `screen_dept01`–`screen_dept06`, `screen_meeting`, `screen_recepcao`,
`screen_lobby`, `screen_descanso`.

## Animações (em `building-completo.gltf`)

| Animação | Efeito |
|---|---|
| `separar_andares` | Os seis andares e a cobertura se separam verticalmente (3 s) |
| `reconstruir_edificio` | Reconstrução do edifício (3 s) |
| `portas_automaticas` | Portas da recepção abrem e fecham (3,5 s) |
| `elevador` | Cabine sobe ao 6º andar e retorna (9 s) |
| `veiculo_estacionando` | Veículo atravessa o estacionamento até a vaga (5 s) |

Funcionários: animações corporativas nos arquivos de figurino
(`assets/characters/outfits/`), incluindo sentar, caminhar, conversar e reunião.

## Realismo

Materiais PBR (metallic/roughness), vidros transparentes com reflexo, texturas
otimizadas de 512 px (pisos, asfalto, grama, calçada) com normal map, sombras de
contato via shadow map na prévia, iluminação diurna (hemisfério + sol direcional).
Geometria comprimida com Draco; edifício completo ≈ 2,7 MB.

## Fontes e regeneração

Gerado por `scripts/build-building.mjs` + `scripts/make-textures.py` (neste
repositório). Não há arquivo .blend: a modelagem é procedural em código, o que
permite regenerar e ajustar dimensões sem software proprietário.
