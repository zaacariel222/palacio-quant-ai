# Personagens Realistas — Ready Player Me + Mixamo

Os personagens CC0 versionados (Quaternius) são estilizados. Para o salto de realismo pedido, o caminho recomendado é **Ready Player Me** (avatares humanos realistas em GLB, rig compatível com animações Mixamo) + **Mixamo** (biblioteca de animações corporativas). Nenhum dos dois exige compra para começar: RPM tem plano gratuito com API; Mixamo é gratuito com conta Adobe.

## 1. Gerar os 24 avatares (Ready Player Me)

1. Criar conta em https://readyplayer.me e um aplicativo (Developer Dashboard).
2. Para cada funcionário de `characters/variations.json`, criar o avatar no criador web ou via API (`POST https://api.readyplayer.me/v1/avatars`), usando corpo, tom de pele, cabelo e roupa corporativa correspondentes.
3. Baixar o GLB com parâmetros de otimização: `https://models.readyplayer.me/<avatar-id>.glb?quality=medium&textureAtlas=1024&meshLod=1` (LOD médio e atlas de textura reduzem o custo de 24 avatares simultâneos).
4. Salvar como `assets/characters/rpm/<agent_id>.glb` e registrar o avatar-id no manifesto.

Roupas corporativas: o catálogo RPM inclui ternos, camisas sociais, blazers e roupas casuais de escritório; usar a paleta por departamento de `variations.json` como guia de cores.

## 2. Animações corporativas (Mixamo)

Baixar em https://www.mixamo.com (conta Adobe gratuita), formato **FBX Binary, 30 fps, "In Place"** para locomoção:

| Ação | Clipe Mixamo |
|---|---|
| Caminhar | Walking |
| Caminhar formal | Walking (variante) / Strut Walking |
| Sentar / levantar | Sitting / Standing Up |
| Digitar | Typing |
| Conversar em pé | Talking |
| Conversar sentado | Sitting Talking |
| Apontar | Pointing |
| Apresentar relatório | Presenting / Talking With Hands |
| Reunião (gesticular) | Sitting Talking, Talking On Phone |
| Aguardar | Idle, Idle (braços cruzados) |
| Aperto de mão | Shaking Hands |

Converter FBX → GLB e retargetar ao rig RPM (mesmo esqueleto Mixamo): Blender (importar FBX, exportar glTF) ou `fbx2gltf`. As animações UAL (CC0) já versionadas cobrem caminhar, sentar, levantar, conversar e aguardar; a Mixamo complementa digitar, apontar e apresentar.

**Licença Mixamo**: uso permitido em projetos comerciais; redistribuição dos arquivos brutos não é permitida. Baixar na conta da Palácio Digital e manter os arquivos no repositório privado do frontend (não neste repositório público).

## 3. Alternativas pagas (requerem aprovação de compra)

- **CGTrader / TurboSquid**: pacotes de "business people" rigged e animados (US$ 50–300 por pacote), licença comercial por assento.
- **Reallusion Character Creator + ActorCore**: humanos realistas com animações corporativas, licença comercial de conteúdo.
- **Ready Player Me Pro**: mais roupas e acessórios corporativos.

## 4. Orçamento de desempenho (24 funcionários simultâneos)

- Geometria: ≤ 15 mil triângulos por personagem (LOD1), ≤ 5 mil (LOD2 para andares distantes).
- Texturas: atlas 1024×1024 por personagem, comprimido (KTX2/Basis).
- Materiais compartilhados por departamento (6 paletas), instanciamento de mobiliário repetido.
- Animações: um `AnimationMixer` por personagem, clipes compartilhados entre todos (mesmo rig).
- Draw calls alvo: < 300 na cena completa.
