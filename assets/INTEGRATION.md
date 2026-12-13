# Integração com Three.js / React Three Fiber

## Carregamento

Os modelos são `.gltf` com Draco + quantização. Configure os decodificadores uma vez:

```tsx
import { useGLTF } from '@react-three/drei'

useGLTF.preload('/assets/furniture/desk.gltf')

function Desk(props) {
  const { scene } = useGLTF('/assets/furniture/desk.gltf', true) // true = Draco
  return <primitive object={scene} {...props} />
}
```

Com `GLTFLoader` puro: `loader.setDRACOLoader(dracoLoader)` apontando para o decoder hospedado (CDN do three.js ou `/draco/` local).

## Personagens e animações

Um esqueleto universal para todos: carregue o personagem-base uma vez, clone com `SkeletonUtils.clone` e compartilhe os clipes de `ual1-office.gltf` / `ual2-office.gltf` entre os 24 mixers.

```tsx
import { useAnimations } from '@react-three/drei'
import * as SkeletonUtils from 'three/examples/jsm/utils/SkeletonUtils.js'

function Employee({ variation, event }) {
  const base = useGLTF('/assets/characters/mannequin-universal.gltf', true)
  const clips1 = useGLTF('/assets/animations/ual1-office.gltf', true)
  const scene = useMemo(() => SkeletonUtils.clone(base.scene), [base])
  const { actions } = useAnimations(clips1.animations, scene)
  // Aplique variation.skin_tone e a paleta do departamento aos materiais.
  // Toque a sequência de animations/event-map.json para o evento recebido.
}
```

## Ligação com os eventos do escritório

O backend emite eventos WebSocket (`agent_started`, `meeting_started`, `decision_created`, ...). O mapa completo evento → comportamento está em `animations/event-map.json`. Padrão recomendado:

1. Ao receber um evento, localize o funcionário pelo `agent_id`.
2. Execute a sequência (ex.: levantar → caminhar até a sala → sentar) com crossfade de 0,3 s entre clipes.
3. Locomação: `Walk_Formal_Loop` com deslocamento por caminho (waypoints por andar); clipes são "in place", o deslocamento é do código.

## Desempenho com 24 funcionários

- Clones compartilham geometria e materiais: troque apenas cores via material clonado por departamento (6 materiais de roupa).
- Mobiliário repetido (mesas/cadeiras/monitores): `InstancedMesh` ou clones com geometria compartilhada.
- LOD: prédios `low-detail-*` para o entorno; personagens de andares fora de foco com mixer pausado.
- Pré-carregue os `.gltf` dos andares visíveis; o total otimizado desta branch é ~4 MB.
