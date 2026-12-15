/*
 * PALÁCIO QUANT AI — SECRET ISLAND V5.0
 * Experiência tridimensional navegável da sede em ilha particular.
 *
 * Reaproveita os modelos da branch muse/3d-assets (edifício de seis andares,
 * 24 funcionários + recepcionista, veículos) e constrói proceduralmente a
 * ilha, o oceano, a marina, o heliponto e a abertura cinematográfica.
 * Nenhum dado financeiro é inventado: as telas aguardam o backend e os
 * eventos WebSocket apenas disparam animações (ver assets/animations/event-map.json).
 * Ambiente de SIMULAÇÃO.
 */
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js'
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js'
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js'
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js'
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js'
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js'

const params = new URLSearchParams(location.search)
const $ = (id) => document.getElementById(id)
const clamp = (v, a, b) => Math.min(b, Math.max(a, v))
const lerp = (a, b, t) => a + (b - a) * t
const smooth = (t) => t * t * (3 - 2 * t)
const rand = (() => { let s = 20261214; return () => (s = (s * 16807) % 2147483647) / 2147483647 })()
const FH = 3.4 // pé-direito
/* texturas procedurais (sem arquivos externos): detalhe, asfalto, mármore, madeira, casca */
function canvasTexture(size, draw, rx = 1, ry = 1) {
  const c = document.createElement('canvas'); c.width = c.height = size
  draw(c.getContext('2d'), size)
  const t = new THREE.CanvasTexture(c)
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rx, ry)
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8
  return t
}
const leafClusterTex = canvasTexture(512, (g, n) => {
  g.clearRect(0, 0, n, n)
  const leaf = (x, y, len, ang, hue, li, alpha) => {
    g.save(); g.translate(x, y); g.rotate(ang)
    g.fillStyle = `hsla(${hue},38%,${li}%,${alpha})`
    g.beginPath()
    g.moveTo(-len / 2, 0)
    g.quadraticCurveTo(-len * 0.12, -len * 0.3, len / 2, 0)
    g.quadraticCurveTo(-len * 0.12, len * 0.3, -len / 2, 0)
    g.fill()
    g.strokeStyle = `hsla(${hue},40%,${Math.min(li + 16, 62)}%,${alpha * 0.75})`
    g.lineWidth = 1
    g.beginPath(); g.moveTo(-len / 2, 0); g.lineTo(len / 2, 0); g.stroke()
    g.restore()
  }
  // camada profunda escura (silhueta), depois luz por cima
  for (let layer = 0; layer < 4; layer++) {
    const count = 1500 - layer * 220
    for (let i = 0; i < count; i++) {
      const a = rand() * Math.PI * 2
      const r = Math.pow(rand(), 0.5) * n * (0.5 - layer * 0.035)
      const x = n / 2 + Math.cos(a) * r
      const y = n / 2 + Math.sin(a) * r * 0.94
      const depth = 1 - r / (n * 0.52)              // centro mais fundo
      const topLight = 1 - (y / n)                  // topo recebe luz
      const hue = 92 + rand() * 42 + (rand() < 0.06 ? 26 : 0)
      const li = 5 + layer * 4 + topLight * 8 - depth * 4 + rand() * 7
      leaf(x, y, 13 + rand() * 20 - layer * 1.6, rand() * Math.PI, hue, Math.max(li, 5), 0.97)
    }
  }
  // pontos de luz nas bordas superiores
  for (let i = 0; i < 420; i++) {
    const a = -Math.PI * (0.15 + rand() * 0.7)
    const r = n * (0.3 + rand() * 0.19)
    leaf(n / 2 + Math.cos(a) * r, n / 2 + Math.sin(a) * r * 0.94,
      9 + rand() * 13, rand() * Math.PI, 84 + rand() * 34, 23 + rand() * 14, 0.95)
  }
})
const grassTuftTex = canvasTexture(256, (g, n) => {
  g.clearRect(0, 0, n, n)
  for (let i = 0; i < 340; i++) {
    const x = n * 0.08 + rand() * n * 0.84
    const h = n * (0.42 + rand() * 0.55)
    const lean = (rand() - 0.5) * n * 0.34
    const hue = 88 + rand() * 40, li = 15 + rand() * 26
    g.strokeStyle = `hsla(${hue},48%,${li}%,.97)`
    g.lineWidth = 1.3 + rand() * 1.7
    g.beginPath(); g.moveTo(x, n)
    g.quadraticCurveTo(x + lean * 0.3, n - h * 0.6, x + lean, n - h)
    g.stroke()
  }
})
const frondTex = canvasTexture(256, (g, n) => {
  g.clearRect(0, 0, n, n)
  g.strokeStyle = 'rgba(74,96,44,.95)'; g.lineWidth = 5
  g.beginPath(); g.moveTo(n / 2, n); g.quadraticCurveTo(n / 2 + 8, n / 2, n / 2, 6); g.stroke()
  for (let i = 0; i < 110; i++) {
    const t = i / 110, y = n - t * (n - 14), len = (1 - t * 0.72) * n * 0.46
    for (const dir of [-1, 1]) {
      const hue = 102 + rand() * 26, li = 15 + rand() * 20
      g.strokeStyle = `hsla(${hue},46%,${li}%,.97)`; g.lineWidth = 2.1 - t * 0.9
      g.beginPath(); g.moveTo(n / 2, y)
      g.quadraticCurveTo(n / 2 + dir * len * 0.55, y - len * 0.16, n / 2 + dir * len, y + len * 0.24)
      g.stroke()
    }
  }
})
const detailTex = canvasTexture(256, (g, n) => {
  g.fillStyle = '#e3e3e3'; g.fillRect(0, 0, n, n)
  for (let i = 0; i < 900; i++) {
    const v = 150 + Math.floor(rand() * 105)
    g.fillStyle = `rgba(${v},${v},${v},.26)`
    g.beginPath(); g.arc(rand() * n, rand() * n, 1 + rand() * 7, 0, 7); g.fill()
  }
  for (let i = 0; i < 2600; i++) {
    const v = 110 + Math.floor(rand() * 145)
    g.fillStyle = `rgba(${v},${v},${v},.42)`; g.fillRect(rand() * n, rand() * n, 1.6, 1.6)
  }
}, 70, 70)
const asphaltTex = canvasTexture(256, (g, n) => {
  g.fillStyle = '#33373e'; g.fillRect(0, 0, n, n)
  for (let i = 0; i < 5200; i++) {
    const v = 38 + Math.floor(rand() * 70)
    g.fillStyle = `rgb(${v},${v + 3},${v + 8})`; g.fillRect(rand() * n, rand() * n, 1.8, 1.8)
  }
  for (let i = 0; i < 26; i++) {
    g.fillStyle = 'rgba(18,20,24,.35)'
    g.beginPath(); g.ellipse(rand() * n, rand() * n, 14 + rand() * 40, 6 + rand() * 16, rand() * 3, 0, 7); g.fill()
  }
})
const marbleTex = canvasTexture(512, (g, n) => {
  g.fillStyle = '#e9e4d8'; g.fillRect(0, 0, n, n)
  for (let i = 0; i < 46; i++) {
    g.strokeStyle = i % 5 ? 'rgba(140,138,128,.4)' : 'rgba(180,150,95,.45)'
    g.lineWidth = 0.7 + rand() * 1.8; g.beginPath()
    let x = rand() * n, y = 0; g.moveTo(x, y)
    while (y < n) { y += 18 + rand() * 30; x += (rand() - 0.5) * 64; g.lineTo(x, y) }
    g.stroke()
  }
}, 3, 3)
const woodTex = canvasTexture(256, (g, n) => {
  g.fillStyle = '#84643f'; g.fillRect(0, 0, n, n)
  for (let y = 0; y < n; y += 32) {
    g.fillStyle = `rgba(${105 + rand() * 40},${74 + rand() * 26},${42 + rand() * 16},.85)`
    g.fillRect(0, y, n, 30)
    g.fillStyle = 'rgba(40,26,14,.8)'; g.fillRect(0, y + 30, n, 2)
    for (let i = 0; i < 26; i++) {
      g.strokeStyle = 'rgba(70,48,26,.35)'; g.lineWidth = 1; g.beginPath()
      const yy = y + 3 + rand() * 26; g.moveTo(0, yy); g.bezierCurveTo(n * .3, yy + rand() * 4 - 2, n * .7, yy + rand() * 4 - 2, n, yy); g.stroke()
    }
  }
}, 3, 3)
const barkTex = canvasTexture(128, (g, n) => {
  g.fillStyle = '#5d4630'; g.fillRect(0, 0, n, n)
  for (let i = 0; i < 130; i++) {
    g.strokeStyle = `rgba(${34 + rand() * 60},${24 + rand() * 40},${14 + rand() * 24},.8)`
    g.lineWidth = 1 + rand() * 3; g.beginPath()
    const x = rand() * n; g.moveTo(x, 0); g.lineTo(x + (rand() - .5) * 22, n); g.stroke()
  }
}, 2, 3)
const DEPT_NAMES = ['Recepção e Inteligência de Mercado', 'Análise Técnica', 'Inteligência Quantitativa',
  'Proteção Patrimonial', 'Conselho Executivo', 'Execução e Auditoria']
const DEPT_FLOOR = { '01_inteligencia_de_mercado': 1, '02_analise_tecnica': 2, '03_inteligencia_quantitativa': 3,
  '04_protecao_patrimonial': 4, '05_conselho_executivo': 5, '06_execucao_e_auditoria': 6 }

/* ------------------------------------------------------------------ base */
const canvas = $('scene')
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' })
renderer.shadowMap.enabled = true
renderer.shadowMap.type = THREE.PCFSoftShadowMap
renderer.toneMapping = THREE.ACESFilmicToneMapping
renderer.toneMappingExposure = 1.08
renderer.outputColorSpace = THREE.SRGBColorSpace

const scene = new THREE.Scene()
scene.fog = new THREE.Fog(0xcfe4f2, 165, 840)
const camera = new THREE.PerspectiveCamera(46, 1, 0.1, 2400)
camera.position.set(150, 42, 190)
const controls = new OrbitControls(camera, canvas)
controls.target.set(0, 9, 0)
controls.enableDamping = true
controls.dampingFactor = 0.06
controls.maxPolarAngle = Math.PI * 0.515
controls.minDistance = 4
controls.maxDistance = 420

/* pós-processamento cinematográfico: bloom + vinheta + gradação (média/alta/ultra) */
const composer = new EffectComposer(renderer)
composer.addPass(new RenderPass(scene, camera))
const bloomPass = new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), 0.32, 0.55, 0.82)
composer.addPass(bloomPass)
const gradePass = new ShaderPass({
  uniforms: { tDiffuse: { value: null } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
  fragmentShader: `uniform sampler2D tDiffuse; varying vec2 vUv;
    void main(){ vec4 c = texture2D(tDiffuse, vUv);
      float lum = dot(c.rgb, vec3(0.299, 0.587, 0.114));
      c.rgb = mix(vec3(lum), c.rgb, 1.13);                    // saturação
      c.rgb = (c.rgb - 0.5) * 1.1 + 0.5;                     // contraste suave
      c.rgb += vec3(0.012, 0.004, -0.01) * smoothstep(0.4, 1.0, lum); // altas luzes quentes
      float d = distance(vUv, vec2(0.5, 0.46));
      c.rgb *= 1.0 - smoothstep(0.52, 0.98, d) * 0.34;        // vinheta
      gl_FragColor = c; }`,
})
composer.addPass(gradePass)
composer.addPass(new OutputPass())
let postEnabled = true

const pmrem = new THREE.PMREMGenerator(renderer)
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture
scene.environmentIntensity = 0.55

const hemi = new THREE.HemisphereLight(0xd9efff, 0x49603e, 0.95)
scene.add(hemi)
const sun = new THREE.DirectionalLight(0xfff2dd, 2.6)
sun.castShadow = true
sun.shadow.mapSize.set(2048, 2048)
sun.shadow.camera.left = -70; sun.shadow.camera.right = 70
sun.shadow.camera.top = 70; sun.shadow.camera.bottom = -70
sun.shadow.camera.near = 10; sun.shadow.camera.far = 420
sun.shadow.bias = -0.0004
sun.shadow.normalBias = 0.025
sun.shadow.radius = 4
scene.add(sun, sun.target)
const moon = new THREE.DirectionalLight(0x9db8e8, 0)
moon.position.set(-60, 90, -40)
scene.add(moon)

/* céu com gradiente + sol/lua em shader */
const skyUniforms = {
  topColor: { value: new THREE.Color(0x2f6fb4) },
  horizonColor: { value: new THREE.Color(0xcfe4f2) },
  sunDir: { value: new THREE.Vector3(0.5, 0.7, 0.3) },
  sunColor: { value: new THREE.Color(0xffe9bb) },
  sunI: { value: 1 },
}
const sky = new THREE.Mesh(new THREE.SphereGeometry(1100, 32, 18), new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, fog: false, uniforms: skyUniforms,
  vertexShader: `varying vec3 vDir; void main(){ vDir = normalize(position);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
  fragmentShader: `varying vec3 vDir; uniform vec3 topColor, horizonColor, sunDir, sunColor; uniform float sunI;
    void main(){ float h = clamp(vDir.y, -0.08, 1.0);
      vec3 col = mix(horizonColor, topColor, pow(max(h,0.0), 0.55));
      float d = max(dot(normalize(vDir), normalize(sunDir)), 0.0);
      col += sunColor * (pow(d, 900.0) * 3.6 + pow(d, 180.0) * 0.55 + pow(d, 18.0) * 0.22) * sunI;
      col = mix(col, horizonColor * 1.04, pow(1.0 - max(h, 0.0), 7.0) * 0.55);
      gl_FragColor = vec4(col, 1.0); }`,
}))
scene.add(sky)

/* estrelas */
const starGeo = new THREE.BufferGeometry()
{
  const pts = []
  for (let i = 0; i < 1400; i++) {
    const a = rand() * Math.PI * 2, e = Math.acos(rand() * 0.92)
    pts.push(1000 * Math.sin(e) * Math.cos(a), 1000 * Math.cos(e) + 30, 1000 * Math.sin(e) * Math.sin(a))
  }
  starGeo.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3))
}
const stars = new THREE.Points(starGeo, new THREE.PointsMaterial({
  color: 0xdceaff, size: 1.7, sizeAttenuation: false, transparent: true, opacity: 0, fog: false, depthWrite: false }))
scene.add(stars)

/* nuvens (sprites suaves) */
function cloudTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 256
  const g = c.getContext('2d')
  for (let i = 0; i < 46; i++) {
    const x = 40 + rand() * 176, y = 96 + rand() * 64, r = 18 + rand() * 42
    const gr = g.createRadialGradient(x, y - r * 0.25, 0, x, y, r)
    gr.addColorStop(0, 'rgba(255,255,255,.6)'); gr.addColorStop(0.65, 'rgba(232,238,246,.34)'); gr.addColorStop(1, 'rgba(198,210,226,0)')
    g.fillStyle = gr; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill()
  }
  return new THREE.CanvasTexture(c)
}
const clouds = new THREE.Group()
{
  const tex = cloudTexture()
  for (let i = 0; i < 26; i++) {
    const m = new THREE.SpriteMaterial({ map: tex, transparent: true, opacity: 0.5 + rand() * 0.35, depthWrite: false, fog: false })
    const s = new THREE.Sprite(m)
    const a = rand() * Math.PI * 2, r = 260 + rand() * 520
    s.position.set(Math.cos(a) * r, 120 + rand() * 90, Math.sin(a) * r)
    s.scale.set(180 + rand() * 220, 52 + rand() * 46, 1)
    s.userData.speed = 0.7 + rand() * 1.1
    clouds.add(s)
  }
}
scene.add(clouds)

/* ------------------------------------------------------- relevo da ilha */
function noise2(x, z) {
  return Math.sin(x * 0.11 + z * 0.07) * 0.55 + Math.sin(x * 0.043 - z * 0.09) * 0.8 +
         Math.sin((x + z) * 0.021) * 1.1 + Math.sin(x * 0.31) * Math.cos(z * 0.27) * 0.22
}
const gauss = (x, z, cx, cz, r, h) => h * Math.exp(-((x - cx) ** 2 + (z - cz) ** 2) / (r * r))
function terrainHeight(x, z) {
  const r = Math.hypot(x, z)
  let h = 3.2 + noise2(x, z) * 1.5
  h += gauss(x, z, -56, -46, 34, 25)          // montanha principal (cachoeira)
  h += gauss(x, z, 54, -58, 30, 15)           // morro secundário
  h += gauss(x, z, -64, 34, 26, 8)
  h += gauss(x, z, 66, 18, 24, 6.5)
  const fall = smooth(clamp((104 - r) / 34, 0, 1))
  h = lerp(-5.5, h, fall)
  // platô da sede (edifício, praça, estacionamento)
  const dx = Math.max(Math.abs(x) - 30, 0), dz = Math.max(Math.abs(z - 6) - 30, 0)
  const plateau = smooth(clamp(1 - Math.hypot(dx, dz) / 26, 0, 1))
  h = lerp(h, 0, plateau)
  // platô do heliponto
  const heli = smooth(clamp(1 - Math.hypot(x - 50, z - 30) / 15, 0, 1))
  h = lerp(h, 1.6, heli * 0.92)
  return h
}
{
  const SEG = 190, SIZE = 230
  const geo = new THREE.PlaneGeometry(SIZE, SIZE, SEG, SEG)
  geo.rotateX(-Math.PI / 2)
  const pos = geo.attributes.position
  const colors = new Float32Array(pos.count * 3)
  const cSand = new THREE.Color(0xe9dcbc), cGrass = new THREE.Color(0x4a7d3e),
    cForest = new THREE.Color(0x2b5c31), cRock = new THREE.Color(0x7a766c), cDeep = new THREE.Color(0xcbbd97)
  const tmp = new THREE.Color()
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), z = pos.getZ(i), h = terrainHeight(x, z)
    pos.setY(i, h)
    const slope = Math.abs(terrainHeight(x + 1.6, z) - h) + Math.abs(terrainHeight(x, z + 1.6) - h)
    if (h < 0.55) tmp.copy(cSand).lerp(cDeep, clamp(-h / 4, 0, 1))
    else if (slope > 1.15 || h > 17) tmp.copy(cRock)
    else tmp.copy(cGrass).lerp(cForest, clamp((h - 2) / 9 + noise2(x * 2, z * 2) * 0.18, 0, 1))
    const v = 0.94 + rand() * 0.1
    colors.set([tmp.r * v, tmp.g * v, tmp.b * v], i * 3)
  }
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3))
  geo.computeVertexNormals()
  const terrainMat = new THREE.MeshStandardMaterial({ vertexColors: true, map: detailTex, bumpMap: detailTex, bumpScale: 0.55, roughness: 0.97, metalness: 0 })
  terrainMat.name = 'real-terrain'
  const terrain = new THREE.Mesh(geo, terrainMat)
  terrain.receiveShadow = true
  scene.add(terrain)
}

/* ------------------------------------------------------------- oceano */
const oceanUniforms = {
  uTime: { value: 0 },
  uDeep: { value: new THREE.Color(0x06304e) },
  uShallow: { value: new THREE.Color(0x1b8aa0) },
  uSky: { value: new THREE.Color(0xbfe0f2) },
  uSunDir: { value: new THREE.Vector3(0.5, 0.7, 0.3) },
  uSunColor: { value: new THREE.Color(0xffe9bb) },
  uNight: { value: 0 },
}
const ocean = new THREE.Mesh(new THREE.PlaneGeometry(2200, 2200, 150, 150), new THREE.ShaderMaterial({
  transparent: true, uniforms: oceanUniforms, fog: false,
  vertexShader: `
    uniform float uTime; varying vec3 vWorld; varying vec3 vNormalW;
    float wave(vec2 p){ return sin(p.x*0.11 + uTime*1.15)*0.16 + sin(p.y*0.14 - uTime*0.9)*0.13
      + sin((p.x+p.y)*0.045 + uTime*0.55)*0.22; }
    void main(){ vec4 wp = modelMatrix * vec4(position,1.0);
      float amp = smoothstep(70.0, 150.0, length(wp.xz)) * 0.9 + 0.25;
      wp.y += wave(wp.xz) * amp;
      float e = 2.4;
      float hx = wave(wp.xz + vec2(e,0.0)) - wave(wp.xz - vec2(e,0.0));
      float hz = wave(wp.xz + vec2(0.0,e)) - wave(wp.xz - vec2(0.0,e));
      vNormalW = normalize(vec3(-hx*amp/(2.0*e), 1.0, -hz*amp/(2.0*e)));
      vWorld = wp.xyz;
      gl_Position = projectionMatrix * viewMatrix * wp; }`,
  fragmentShader: `
    uniform float uTime, uNight; uniform vec3 uDeep, uShallow, uSky, uSunDir, uSunColor;
    varying vec3 vWorld; varying vec3 vNormalW;
    void main(){ float r = length(vWorld.xz);
      vec3 viewDir = normalize(cameraPosition - vWorld);
      vec2 p1 = vWorld.xz * 0.55 + vec2(uTime * 0.55, uTime * 0.32);
      vec2 p2 = vWorld.xz * 1.45 - vec2(uTime * 0.8, -uTime * 0.5);
      vec2 p3 = vWorld.xz * 3.6 + vec2(-uTime * 1.4, uTime * 1.1);
      vec3 detail = vec3(sin(p1.x) * cos(p1.y) * 0.05 + sin(p2.x * 1.7) * 0.03 + sin(p3.x + p3.y) * 0.016, 0.0,
                         cos(p1.y) * sin(p1.x) * 0.05 + cos(p2.y * 1.6) * 0.03 + cos(p3.y - p3.x) * 0.016);
      float detailFade = exp(-length(vWorld.xz - cameraPosition.xz) * 0.004);
      vec3 n = normalize(vNormalW + detail * (0.25 + 0.75 * detailFade));
      float fres = pow(1.0 - max(dot(viewDir, n), 0.0), 3.0);
      vec3 base = mix(uShallow, uDeep, smoothstep(78.0, 190.0, r));
      vec3 col = mix(base, uSky, clamp(fres*0.5 + 0.05, 0.0, 1.0));
      vec3 hv = normalize(viewDir + normalize(uSunDir));
      float spec = max(dot(n, hv), 0.0);
      col += uSunColor * (pow(spec, 620.0) * 2.6 + pow(spec, 60.0) * 0.16) * (1.0 - uNight * 0.85);
      float foamBand = smoothstep(97.0, 88.0, r) * smoothstep(76.0, 86.0, r);
      float foam = foamBand * smoothstep(0.35, 0.95, sin(r*1.35 - uTime*1.9 + sin(atan(vWorld.z, vWorld.x)*14.0)*1.6) * 0.5 + 0.5);
      float foamNoise = sin(vWorld.x * 2.3 + uTime * 2.0) * sin(vWorld.z * 2.7 - uTime * 1.6);
      col = mix(col, vec3(0.97), foam * (0.34 + 0.3 * smoothstep(-0.4, 0.9, foamNoise)));
      col = mix(col, uSky, smoothstep(320.0, 950.0, r) * 0.55); // perspectiva aérea
      col *= 1.0 - uNight * 0.72;
      float alpha = mix(0.88, 0.97, smoothstep(80.0, 170.0, r));
      gl_FragColor = vec4(col, alpha); }`,
}))
ocean.rotation.x = -Math.PI / 2
ocean.position.y = -0.32
scene.add(ocean)

/* ---------------------------------------------- vegetação (instancing) */
const windUniform = { value: 0 }
function addWind(mat, strength) {
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uWindTime = windUniform
    sh.vertexShader = 'uniform float uWindTime;\n' + sh.vertexShader.replace('#include <begin_vertex>',
      `#include <begin_vertex>
       #ifdef USE_INSTANCING
         float ph = instanceMatrix[3][0] * 0.37 + instanceMatrix[3][2] * 0.53;
         float sway = sin(uWindTime * 1.6 + ph) + sin(uWindTime * 2.7 + ph * 1.7) * 0.4;
         transformed.x += sway * ${strength.toFixed(3)} * max(position.y, 0.0);
         transformed.z += cos(uWindTime * 1.3 + ph) * ${(strength * 0.6).toFixed(3)} * max(position.y, 0.0);
       #endif`)
  }
  return mat
}
const roadCurve = new THREE.CatmullRomCurve3([
  [0, 31], [24, 27], [37, 13], [39, -8], [27, -25], [0, -29], [-27, -25], [-39, -8], [-37, 13], [-24, 27],
].map(([x, z]) => new THREE.Vector3(x, 0, z)), true, 'catmullrom', 0.6)
const roadSamples = roadCurve.getSpacedPoints(160)
const nearRoad = (x, z, d) => roadSamples.some((p) => (p.x - x) ** 2 + (p.z - z) ** 2 < d * d)
function scatter(count, test) {
  const out = []
  let guard = count * 40
  while (out.length < count && guard-- > 0) {
    const a = rand() * Math.PI * 2, r = 24 + Math.pow(rand(), 0.72) * 66
    const x = Math.cos(a) * r, z = Math.sin(a) * r, h = terrainHeight(x, z)
    if (test(x, z, h, r)) out.push([x, h, z])
  }
  return out
}
const vegGroup = new THREE.Group(); scene.add(vegGroup)
let treeCanopy, palmFronds
{
  const dummy = new THREE.Object3D(), col = new THREE.Color()
  // árvores tropicais: tronco + copa instanciados
  const spots = scatter(950, (x, z, h) => h > 0.9 && h < 19 && !nearRoad(x, z, 6.5) &&
    !(Math.abs(x) < 33 && z > -24 && z < 36) && Math.hypot(x - 50, z - 30) > 13 && Math.hypot(x + 40, z + 24) > 9)
  const trunkParts = []
  const mainTrunk = new THREE.CylinderGeometry(0.14, 0.36, 3.6, 9); mainTrunk.translate(0, 1.8, 0)
  trunkParts.push(mainTrunk)
  for (let rI = 0; rI < 5; rI++) {
    const root = new THREE.CylinderGeometry(0.05, 0.13, 1.05, 6)
    root.translate(0, 0.5, 0); root.rotateZ(0.85); root.rotateY((rI / 5) * Math.PI * 2 + 0.4)
    root.translate(0, 0.32, 0)
    trunkParts.push(root)
  }
  for (let b = 0; b < 7; b++) {
    const branch = new THREE.CylinderGeometry(0.045, 0.11, 1.9, 6)
    branch.translate(0, 0.95, 0)
    branch.rotateZ(0.55 + (b % 3) * 0.26); branch.rotateY((b / 7) * Math.PI * 2 + 0.5)
    branch.translate(0, 2.75 + (b % 2) * 0.45, 0)
    trunkParts.push(branch)
  }
  const trunkGeo = mergeGeometries(trunkParts)
  const trunks = new THREE.InstancedMesh(trunkGeo,
    Object.assign(new THREE.MeshStandardMaterial({ map: barkTex, color: 0xe0c9a8, roughness: 1 }), { name: 'real-bark' }), spots.length)
  const cardParts = []
  for (let k = 0; k < 3; k++) {
    const card = new THREE.PlaneGeometry(3.6, 3.1)
    card.rotateY((k / 3) * Math.PI)
    cardParts.push(card)
  }
  const topCard = new THREE.PlaneGeometry(2.55, 2.55)
  topCard.rotateX(-Math.PI / 2); topCard.translate(0, 1.15, 0)
  cardParts.push(topCard)
  const lowCard = new THREE.PlaneGeometry(2.3, 2.3)
  lowCard.rotateX(-Math.PI / 2); lowCard.translate(0, -1.05, 0)
  cardParts.push(lowCard)
  const canopyGeo = mergeGeometries(cardParts); canopyGeo.translate(0, 4.55, 0)
  const canopyMat = addWind(new THREE.MeshStandardMaterial({ map: leafClusterTex, alphaTest: 0.42,
    side: THREE.DoubleSide, roughness: 0.95 }), 0.03)
  treeCanopy = new THREE.InstancedMesh(canopyGeo, canopyMat, spots.length * 7)
  treeCanopy.customDepthMaterial = new THREE.MeshDepthMaterial({
    depthPacking: THREE.RGBADepthPacking, map: leafClusterTex, alphaTest: 0.42 })
  spots.forEach(([x, h, z], i) => {
    const s = 0.55 + rand() * 0.85
    dummy.position.set(x, h - 0.15, z); dummy.rotation.set((rand() - 0.5) * 0.09, rand() * 6.28, (rand() - 0.5) * 0.09)
    dummy.scale.setScalar(s); dummy.updateMatrix()
    trunks.setMatrixAt(i, dummy.matrix)
    const treeTint = 0.56 + rand() * 0.44
    const warm = rand() < 0.14 ? 1.14 : 1
    for (let k = 0; k < 7; k++) {
      const off = k === 0 ? [0, 0.35, 0] : [(rand() - 0.5) * 3.6, -0.7 - rand() * 1.5, (rand() - 0.5) * 3.6]
      dummy.position.set(x + off[0] * s, h - 0.15 + off[1] * s, z + off[2] * s)
      dummy.rotation.set((rand() - 0.5) * 0.6, rand() * 6.28, (rand() - 0.5) * 0.6)
      const cs = s * (k === 0 ? 1.08 : 0.6 + rand() * 0.42)
      dummy.scale.set(cs * (0.85 + rand() * 0.4), cs * (0.78 + rand() * 0.35), cs * (0.85 + rand() * 0.4))
      dummy.updateMatrix()
      treeCanopy.setMatrixAt(i * 7 + k, dummy.matrix)
      const tint = treeTint * (0.85 + rand() * 0.3)
      treeCanopy.setColorAt(i * 7 + k, col.setRGB(tint * 0.9 * warm, tint, tint * 0.86))
    }
  })
  trunks.castShadow = treeCanopy.castShadow = true
  vegGroup.add(trunks, treeCanopy)
  // palmeiras: tronco inclinado + folhas instanciadas ao vento
  const palms = scatter(240, (x, z, h, r) => h > 0.45 && h < 7 && r > 40 && !nearRoad(x, z, 6) &&
    Math.hypot(x - 50, z - 30) > 12)
  const manualPalms = [[-17, 15], [17, 15], [-21, 24], [21, 24], [-15, -14], [16, -14], [44, 38], [57, 40], [-30, 30], [30, 33]]
    .map(([x, z]) => [x, terrainHeight(x, z), z])
  const allPalms = palms.concat(manualPalms)
  const pTrunkGeo = new THREE.CylinderGeometry(0.13, 0.26, 6.4, 7); pTrunkGeo.translate(0, 3.2, 0)
  const pTrunks = new THREE.InstancedMesh(pTrunkGeo,
    Object.assign(new THREE.MeshStandardMaterial({ map: barkTex, color: 0xecd8b4, roughness: 1 }), { name: 'real-bark' }), allPalms.length)
  const leafGeo = new THREE.PlaneGeometry(1.65, 3.5, 1, 10)
  {
    const pos = leafGeo.attributes.position
    for (let i = 0; i < pos.count; i++) {
      const t = (pos.getY(i) + 1.75) / 3.5
      pos.setZ(i, -Math.pow(t, 2) * 1.05) // arco para baixo
      pos.setX(i, pos.getX(i) * (1 - t * 0.35))
    }
    leafGeo.computeVertexNormals()
    leafGeo.translate(0, 1.75, 0)
    leafGeo.rotateX(-Math.PI / 2)
  }
  const frondMat = addWind(new THREE.MeshStandardMaterial({ map: frondTex, alphaTest: 0.38,
    side: THREE.DoubleSide, roughness: 0.9 }), 0.05)
  palmFronds = new THREE.InstancedMesh(leafGeo, frondMat, allPalms.length * 11)
  palmFronds.customDepthMaterial = new THREE.MeshDepthMaterial({
    depthPacking: THREE.RGBADepthPacking, map: frondTex, alphaTest: 0.38 })
  let fi = 0
  allPalms.forEach(([x, h, z], i) => {
    const s = 0.8 + rand() * 0.55, tilt = (rand() - 0.5) * 0.24, rot = rand() * 6.28
    dummy.position.set(x, h - 0.1, z); dummy.rotation.set(tilt, rot, tilt * 0.7); dummy.scale.setScalar(s)
    dummy.updateMatrix(); pTrunks.setMatrixAt(i, dummy.matrix)
    const top = new THREE.Vector3(0, 6.4, 0).applyEuler(dummy.rotation).multiplyScalar(s).add(dummy.position)
    for (let k = 0; k < 11; k++) {
      dummy.position.copy(top)
      dummy.rotation.set(-(0.22 + rand() * 0.5), (k / 11) * Math.PI * 2 + rand() * 0.35, 0, 'YXZ')
      dummy.scale.set(s, s, s * (0.95 + rand() * 0.3)); dummy.updateMatrix()
      palmFronds.setMatrixAt(fi, dummy.matrix)
      palmFronds.setColorAt(fi++, col.setRGB(0.82 + rand() * 0.36, 0.9 + rand() * 0.3, 0.8 + rand() * 0.3))
    }
  })
  pTrunks.castShadow = palmFronds.castShadow = true
  vegGroup.add(pTrunks, palmFronds)
  const coconuts = new THREE.InstancedMesh(new THREE.SphereGeometry(0.17, 10, 8),
    new THREE.MeshStandardMaterial({ color: 0x6b7a35, roughness: 0.85 }), allPalms.length * 3)
  let ci = 0
  for (const [x, h, z] of allPalms) for (let k = 0; k < 3; k++) {
    dummy.position.set(x + (rand() - .5) * .7, h + 5.6 + rand() * .5, z + (rand() - .5) * .7)
    dummy.rotation.set(0, 0, 0); dummy.scale.setScalar(0.85 + rand() * 0.5); dummy.updateMatrix()
    coconuts.setMatrixAt(ci++, dummy.matrix)
  }
  vegGroup.add(coconuts)
  const bushSpots = scatter(520, (x, z, h) => h > 0.5 && h < 13 && !(Math.abs(x) < 31 && z > -23 && z < 35) && !nearRoad(x, z, 4.5))
  const bushes = new THREE.InstancedMesh(canopyGeo, canopyMat, Math.max(bushSpots.length, 1))
  bushes.customDepthMaterial = treeCanopy.customDepthMaterial
  bushSpots.forEach(([x, h, z], i) => {
    const s = 0.34 + rand() * 0.4
    dummy.position.set(x, h - 2.55 * s, z)
    dummy.rotation.set(0, rand() * 6.28, 0)
    dummy.scale.set(s * (1 + rand() * 0.5), s * 0.72, s * (1 + rand() * 0.5))
    dummy.updateMatrix(); bushes.setMatrixAt(i, dummy.matrix)
    const tint = 0.5 + rand() * 0.42
    bushes.setColorAt(i, col.setRGB(tint * 0.9, tint, tint * 0.86))
  })
  bushes.castShadow = true
  vegGroup.add(bushes)
  const tuftParts = []
  for (let k = 0; k < 2; k++) {
    const card = new THREE.PlaneGeometry(1.05, 0.72)
    card.translate(0, 0.34, 0); card.rotateY(k * Math.PI / 2 + 0.4)
    tuftParts.push(card)
  }
  const tuftMat = addWind(new THREE.MeshStandardMaterial({ map: grassTuftTex, alphaTest: 0.45,
    side: THREE.DoubleSide, roughness: 0.95 }), 0.06)
  const tuftSpots = scatter(2600, (x, z, h) => h > 0.45 && h < 11 && !(Math.abs(x) < 30 && z > -22 && z < 34) && !nearRoad(x, z, 4))
  const tufts = new THREE.InstancedMesh(mergeGeometries(tuftParts), tuftMat, Math.max(tuftSpots.length, 1))
  tuftSpots.forEach(([x, h, z], i) => {
    const s = 0.75 + rand() * 1.15
    dummy.position.set(x, h - 0.04, z)
    dummy.rotation.set(0, rand() * 6.28, 0)
    dummy.scale.set(s, s * (0.8 + rand() * 0.55), s)
    dummy.updateMatrix(); tufts.setMatrixAt(i, dummy.matrix)
    const tint = 0.52 + rand() * 0.44
    tufts.setColorAt(i, col.setRGB(tint * 0.94, tint, tint * 0.88))
  })
  vegGroup.add(tufts)
  // rochas naturais
  const rocks = scatter(210, (x, z, h) => ((h > -1.4 && h < 1.1) || h > 12) && !(Math.abs(x) < 35 && z > -26 && z < 38) && !nearRoad(x, z, 5))
  const rockMesh = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(1, 0),
    new THREE.MeshStandardMaterial({ color: 0x837d72, roughness: 1, flatShading: true }), rocks.length)
  rocks.forEach(([x, h, z], i) => {
    dummy.position.set(x, h + 0.1, z); dummy.rotation.set(rand() * 3, rand() * 3, rand() * 3)
    dummy.scale.set(0.5 + rand() * 2.4, 0.4 + rand() * 1.5, 0.5 + rand() * 2.2); dummy.updateMatrix()
    rockMesh.setMatrixAt(i, dummy.matrix)
    rockMesh.setColorAt(i, col.setHSL(0.09, 0.08 + rand() * 0.08, 0.36 + rand() * 0.2))
  })
  rockMesh.castShadow = rockMesh.receiveShadow = true
  vegGroup.add(rockMesh)
}

/* cachoeira + lagoa */
const waterfallUniforms = { uTime: { value: 0 } }
{
  const top = new THREE.Vector3(-47, terrainHeight(-47, -40) - 1.5, -40)
  const bottom = new THREE.Vector3(-38, 0.7, -23)
  const len = top.distanceTo(bottom)
  const geo = new THREE.PlaneGeometry(4.6, len, 1, 24)
  const fall = new THREE.Mesh(geo, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, uniforms: waterfallUniforms,
    vertexShader: `varying vec2 vUv; void main(){ vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
    fragmentShader: `uniform float uTime; varying vec2 vUv;
      void main(){ float streak = sin(vUv.x*46.0 + sin(vUv.y*9.0 - uTime*3.2)*2.2)*0.5+0.5;
        float flow = fract(vUv.y*2.6 + uTime*0.85);
        float a = (0.32 + streak*0.4) * smoothstep(0.0,0.16,vUv.x) * smoothstep(1.0,0.84,vUv.x)
          * (0.55 + 0.45*smoothstep(0.0,0.5,flow)*smoothstep(1.0,0.5,flow));
        gl_FragColor = vec4(mix(vec3(0.75,0.92,0.97), vec3(1.0), streak), a); }`,
  }))
  fall.position.copy(top).lerp(bottom, 0.5)
  fall.lookAt(fall.position.clone().add(new THREE.Vector3(0.55, 0.12, 1)))
  fall.rotateX(Math.atan2(top.y - bottom.y, Math.hypot(top.x - bottom.x, top.z - bottom.z)) - Math.PI / 2 + 0.32)
  scene.add(fall)
  const lagoon = new THREE.Mesh(new THREE.CircleGeometry(8.5, 36),
    new THREE.MeshPhysicalMaterial({ color: 0x2e9db4, roughness: 0.08, metalness: 0, transparent: true, opacity: 0.86 }))
  lagoon.rotation.x = -Math.PI / 2; lagoon.position.set(-37, 0.62, -21)
  scene.add(lagoon)
}

/* ------------------------------------------------- estradas e trilhas */
function ribbon(points, width, mat, closed = false, yOff = 0.07) {
  const curve = new THREE.CatmullRomCurve3(points, closed, 'catmullrom', 0.6)
  const N = closed ? 220 : 90, verts = [], uvs = [], idx = []
  for (let i = 0; i <= N; i++) {
    const t = i / N, p = curve.getPointAt(t % 1), tan = curve.getTangentAt(t % 1)
    const side = new THREE.Vector3(-tan.z, 0, tan.x).normalize().multiplyScalar(width / 2)
    const a = p.clone().add(side), b = p.clone().sub(side)
    a.y = terrainHeight(a.x, a.z) + yOff; b.y = terrainHeight(b.x, b.z) + yOff
    if (Math.abs(a.x) < 31 && a.z > -25 && a.z < 37) a.y = Math.max(a.y, yOff)
    if (Math.abs(b.x) < 31 && b.z > -25 && b.z < 37) b.y = Math.max(b.y, yOff)
    verts.push(a.x, a.y, a.z, b.x, b.y, b.z); uvs.push(0, t * 60, 1, t * 60)
    if (i < N) { const k = i * 2; idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2) }
  }
  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3))
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2))
  geo.setIndex(idx); geo.computeVertexNormals()
  const mesh = new THREE.Mesh(geo, mat)
  mesh.receiveShadow = true
  scene.add(mesh)
  return curve
}
const asphalt = new THREE.MeshStandardMaterial({ map: asphaltTex, bumpMap: asphaltTex, bumpScale: 0.25, roughness: 0.94 })
  asphalt.name = 'real-asphalt'
ribbon(roadCurve.points, 5.6, asphalt, true)
ribbon([new THREE.Vector3(24, 0, 27), new THREE.Vector3(38, 0, 34), new THREE.Vector3(47, 0, 33)], 4.4, asphalt) // heliponto
ribbon([new THREE.Vector3(37, 0, 13), new THREE.Vector3(50, 0, 30), new THREE.Vector3(58, 0, 48), new THREE.Vector3(63, 0, 60)], 4.4, asphalt) // marina
ribbon([new THREE.Vector3(-27, 0, -25), new THREE.Vector3(-34, 0, -18), new THREE.Vector3(-36, 0, -12)], 1.8,
  new THREE.MeshStandardMaterial({ color: 0xb8a888, roughness: 1 })) // trilha da cachoeira
{ // faixas da via principal
  const dash = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.16, 1.7),
    new THREE.MeshBasicMaterial({ color: 0xf3d894 }), 90)
  const dummy = new THREE.Object3D()
  for (let i = 0; i < 90; i++) {
    const t = i / 90, p = roadCurve.getPointAt(t), tan = roadCurve.getTangentAt(t)
    dummy.position.set(p.x, Math.max(terrainHeight(p.x, p.z), 0) + 0.1, p.z)
    dummy.rotation.set(-Math.PI / 2, 0, Math.atan2(tan.x, tan.z) + Math.PI)
    dummy.updateMatrix(); dash.setMatrixAt(i, dummy.matrix)
  }
  dash.name = 'road-dashes'
  scene.add(dash)
}

/* praça de mármore, fonte e escultura */
const goldMat = new THREE.MeshStandardMaterial({ color: 0xd4af5f, metalness: 0.95, roughness: 0.24 })
const marbleMat = new THREE.MeshStandardMaterial({ map: marbleTex, roughness: 0.2, metalness: 0.04, envMapIntensity: 0.9 })
marbleMat.name = 'real-marble'
let sculpture, fountainJets
{
  const plaza = new THREE.Mesh(new THREE.BoxGeometry(34, 0.18, 13), marbleMat)
  plaza.position.set(0, 0.09, 15.5); plaza.receiveShadow = true; scene.add(plaza)
  const carpet = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.05, 12.6),
    new THREE.MeshStandardMaterial({ color: 0x5c1220, roughness: 0.95 }))
  carpet.position.set(0, 0.2, 14.6); scene.add(carpet)
  const basin = new THREE.Mesh(new THREE.CylinderGeometry(3.4, 3.7, 0.75, 36), marbleMat)
  basin.position.set(11.5, 0.37, 16); basin.castShadow = basin.receiveShadow = true; scene.add(basin)
  const water = new THREE.Mesh(new THREE.CircleGeometry(3.15, 36),
    new THREE.MeshPhysicalMaterial({ color: 0x2e9db4, roughness: 0.05, transparent: true, opacity: 0.88 }))
  water.rotation.x = -Math.PI / 2; water.position.set(11.5, 0.72, 16); scene.add(water)
  sculpture = new THREE.Group()
  const ring1 = new THREE.Mesh(new THREE.TorusGeometry(1.55, 0.09, 14, 64), goldMat)
  const ring2 = new THREE.Mesh(new THREE.TorusGeometry(1.1, 0.07, 14, 56), goldMat)
  ring2.rotation.x = Math.PI / 2.4
  const orb = new THREE.Mesh(new THREE.SphereGeometry(0.34, 24, 18),
    new THREE.MeshStandardMaterial({ color: 0x123a5e, metalness: 0.4, roughness: 0.15, emissive: 0x0a2c4a, emissiveIntensity: 0.7 }))
  sculpture.add(ring1, ring2, orb)
  sculpture.position.set(11.5, 2.6, 16)
  sculpture.traverse((o) => { o.castShadow = true })
  scene.add(sculpture)
  const jetPts = []
  for (let i = 0; i < 260; i++) {
    const a = rand() * Math.PI * 2, r = rand() * 0.5, h = rand()
    jetPts.push(11.5 + Math.cos(a) * (r + h * 1.5), 0.8 + h * 1.7 - h * h * 1.15, 16 + Math.sin(a) * (r + h * 1.5))
  }
  const jg = new THREE.BufferGeometry()
  jg.setAttribute('position', new THREE.Float32BufferAttribute(jetPts, 3))
  fountainJets = new THREE.Points(jg, new THREE.PointsMaterial({ color: 0xcfeef7, size: 0.07, transparent: true, opacity: 0.8 }))
  scene.add(fountainJets)
  // postes da praça e da via
  const lampMat = new THREE.MeshStandardMaterial({ color: 0x2a2f36, metalness: 0.8, roughness: 0.4 })
  window.__lampHeads = []
  const lampSpots = [[-15, 11], [15, 11], [-15, 20], [15, 20], [-24, 27], [24, 27], [37, 13], [-37, 13], [0, -29], [50, 38], [60, 52]]
  for (const [x, z] of lampSpots) {
    const y = Math.max(terrainHeight(x, z), 0)
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.09, 4.4, 8), lampMat)
    pole.position.set(x, y + 2.2, z); pole.castShadow = true; scene.add(pole)
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.17, 14, 10),
      new THREE.MeshStandardMaterial({ color: 0xfff3d0, emissive: 0xffdf9e, emissiveIntensity: 0 }))
    head.position.set(x, y + 4.45, z); scene.add(head)
    window.__lampHeads.push(head.material)
  }
}
const lampHeads = window.__lampHeads; delete window.__lampHeads

/* entrada da garagem subterrânea */
let barrierArm
{
  const g = new THREE.Group()
  const mouth = new THREE.Mesh(new THREE.BoxGeometry(7, 3.1, 0.6),
    new THREE.MeshStandardMaterial({ color: 0x11151c, roughness: 0.9 }))
  mouth.position.set(0, 1.2, 0)
  const frame = new THREE.Mesh(new THREE.BoxGeometry(7.8, 0.5, 1.1), marbleMat)
  frame.position.set(0, 3.0, 0)
  const ramp = new THREE.Mesh(new THREE.BoxGeometry(6.4, 0.15, 9), asphalt)
  ramp.position.set(0, -0.5, 5); ramp.rotation.x = 0.16
  const post = new THREE.Mesh(new THREE.BoxGeometry(0.28, 1.05, 0.28),
    new THREE.MeshStandardMaterial({ color: 0x333a44, metalness: 0.7, roughness: 0.4 }))
  post.position.set(3.7, 0.52, 3.4)
  barrierArm = new THREE.Mesh(new THREE.BoxGeometry(5.6, 0.09, 0.09),
    new THREE.MeshStandardMaterial({ color: 0xe8e8e8, emissive: 0xaa2222, emissiveIntensity: 0.35 }))
  barrierArm.geometry.translate(-2.8, 0, 0)
  barrierArm.position.set(3.7, 1.02, 3.4)
  g.add(mouth, frame, ramp, post, barrierArm)
  g.position.set(23.5, 0, 12); g.rotation.y = -0.5
  g.traverse((o) => { o.castShadow = true; o.receiveShadow = true })
  scene.add(g)
}

/* ------------------------------------------------ marina + iate */
let yacht
{
  const marina = new THREE.Group()
  const wood = new THREE.MeshStandardMaterial({ map: woodTex, bumpMap: woodTex, bumpScale: 0.3, roughness: 0.85 })
  wood.name = 'real-wood'
  for (let i = 0; i < 16; i++) {
    const plank = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.16, 1.05), wood)
    plank.position.set(63 + i * 0.82, 0.55, 60 + i * 0.82)
    plank.rotation.y = -Math.PI / 4; plank.castShadow = plank.receiveShadow = true
    marina.add(plank)
  }
  for (let i = 0; i < 7; i++) {
    const pile = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.14, 2.4, 8), wood)
    pile.position.set(63 + i * 2.1, -0.3, 60 + i * 2.1); marina.add(pile)
  }
  scene.add(marina)
  yacht = new THREE.Group()
  const hullMat = new THREE.MeshPhysicalMaterial({ color: 0xf4f6f8, roughness: 0.18, metalness: 0.1, clearcoat: 0.7 })
  const hullShape = new THREE.Shape()
  hullShape.moveTo(-8.5, 0); hullShape.quadraticCurveTo(-8.8, 1.5, -6.5, 1.9)
  hullShape.lineTo(5.5, 1.9); hullShape.quadraticCurveTo(8.6, 1.6, 9.4, 0.5)
  hullShape.quadraticCurveTo(8.2, -0.7, 5, -0.9); hullShape.lineTo(-6, -0.9)
  hullShape.quadraticCurveTo(-8.4, -0.7, -8.5, 0)
  const hull = new THREE.Mesh(new THREE.ExtrudeGeometry(hullShape, { depth: 3.1, bevelEnabled: true, bevelThickness: 0.5, bevelSize: 0.45, bevelSegments: 3 }), hullMat)
  hull.position.set(0, 0.2, -1.55)
  const stripe = new THREE.Mesh(new THREE.BoxGeometry(15.6, 0.22, 3.9), goldMat)
  stripe.position.set(0, 1.55, 0)
  const cabin = new THREE.Mesh(new THREE.BoxGeometry(7.6, 1.7, 3.1), hullMat)
  cabin.position.set(-1.2, 2.9, 0)
  const glassBand = new THREE.Mesh(new THREE.BoxGeometry(7.7, 0.72, 3.16),
    new THREE.MeshPhysicalMaterial({ color: 0x0d2438, roughness: 0.06, metalness: 0.3 }))
  glassBand.position.set(-1.2, 3.25, 0)
  const flybridge = new THREE.Mesh(new THREE.BoxGeometry(4.4, 0.9, 2.7), hullMat)
  flybridge.position.set(-2.2, 4.15, 0)
  const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.08, 3.6, 8),
    new THREE.MeshStandardMaterial({ color: 0x39424e, metalness: 0.85, roughness: 0.3 }))
  mast.position.set(-3.4, 6.2, 0)
  const radar = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.14, 0.3), hullMat)
  radar.position.set(-3.4, 7.6, 0); radar.name = 'radar'
  yacht.add(hull, stripe, cabin, glassBand, flybridge, mast, radar)
  yacht.traverse((o) => { o.castShadow = true })
  yacht.position.set(79, -0.15, 76); yacht.rotation.y = -Math.PI / 4 + 0.35
  scene.add(yacht)
}

/* ------------------------------------------------ heliponto + helicóptero */
let heli, heliRotor, heliTail
{
  const padY = terrainHeight(50, 30)
  const pad = new THREE.Mesh(new THREE.CylinderGeometry(6.4, 6.9, 0.5, 40),
    new THREE.MeshStandardMaterial({ color: 0x33383f, roughness: 0.85 }))
  pad.position.set(50, padY + 0.1, 30); pad.receiveShadow = true; scene.add(pad)
  const ring = new THREE.Mesh(new THREE.RingGeometry(4.9, 5.35, 48),
    new THREE.MeshBasicMaterial({ color: 0xf3d894, side: THREE.DoubleSide }))
  ring.rotation.x = -Math.PI / 2; ring.position.set(50, padY + 0.37, 30); scene.add(ring)
  const hMat = new THREE.MeshBasicMaterial({ color: 0xffffff })
  for (const [w, d, x, z] of [[0.55, 3.4, -1.05, 0], [0.55, 3.4, 1.05, 0], [2.1, 0.55, 0, 0]]) {
    const bar = new THREE.Mesh(new THREE.PlaneGeometry(w, d), hMat)
    bar.rotation.x = -Math.PI / 2; bar.position.set(50 + x, padY + 0.38, 30 + z); scene.add(bar)
  }
  heli = new THREE.Group()
  const bodyMat = new THREE.MeshPhysicalMaterial({ color: 0x14273d, roughness: 0.16, metalness: 0.35, clearcoat: 0.8 })
  const body = new THREE.Mesh(new THREE.SphereGeometry(1.55, 28, 20), bodyMat)
  body.scale.set(1.55, 0.92, 0.95); body.position.y = 1.55
  const canopy = new THREE.Mesh(new THREE.SphereGeometry(1.28, 24, 16),
    new THREE.MeshPhysicalMaterial({ color: 0x0a1c2e, roughness: 0.05, metalness: 0.25 }))
  canopy.scale.set(1.05, 0.78, 0.88); canopy.position.set(1.25, 1.72, 0)
  const boom = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.42, 5.6, 12), bodyMat)
  boom.rotation.z = Math.PI / 2 - 0.07; boom.position.set(-4.4, 1.95, 0)
  const fin = new THREE.Mesh(new THREE.BoxGeometry(0.75, 1.25, 0.1), bodyMat)
  fin.position.set(-7.15, 2.35, 0)
  const goldStripe = new THREE.Mesh(new THREE.TorusGeometry(1.42, 0.045, 8, 40), goldMat)
  goldStripe.rotation.y = Math.PI / 2; goldStripe.scale.set(1, 0.92, 1); goldStripe.position.set(-0.5, 1.55, 0)
  heliRotor = new THREE.Group()
  for (let i = 0; i < 4; i++) {
    const blade = new THREE.Mesh(new THREE.BoxGeometry(10.6, 0.045, 0.34),
      new THREE.MeshStandardMaterial({ color: 0x1c222b, roughness: 0.5 }))
    blade.rotation.y = i * Math.PI / 4
    heliRotor.add(blade)
  }
  heliRotor.position.set(0, 3.25, 0)
  heliTail = new THREE.Group()
  for (let i = 0; i < 2; i++) {
    const b = new THREE.Mesh(new THREE.BoxGeometry(0.07, 1.7, 0.2),
      new THREE.MeshStandardMaterial({ color: 0x1c222b }))
    b.rotation.x = i * Math.PI / 2; heliTail.add(b)
  }
  heliTail.position.set(-7.15, 2.4, 0.14)
  for (const sz of [-0.95, 0.95]) {
    const skid = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 4.6, 8),
      new THREE.MeshStandardMaterial({ color: 0x39424e, metalness: 0.8, roughness: 0.35 }))
    skid.rotation.z = Math.PI / 2; skid.position.set(0.2, 0.22, sz); heli.add(skid)
    for (const sx of [-1.2, 1.4]) {
      const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 0.95, 8), skid.material)
      leg.position.set(sx, 0.68, sz * 0.82); leg.rotation.x = sz * 0.35; heli.add(leg)
    }
  }
  heli.add(body, canopy, boom, fin, goldStripe, heliRotor, heliTail)
  heli.traverse((o) => { o.castShadow = true })
  heli.position.set(50, padY + 0.36, 30); heli.rotation.y = 0.7
  heli.userData.home = heli.position.clone()
  scene.add(heli)
}

/* pássaros */
const birds = []
{
  const birdMat = new THREE.MeshBasicMaterial({ color: 0x22303e, side: THREE.DoubleSide })
  for (let i = 0; i < 26; i++) {
    const b = new THREE.Group()
    const wl = new THREE.Mesh(new THREE.PlaneGeometry(1.15, 0.34), birdMat)
    wl.geometry = wl.geometry.clone(); wl.geometry.rotateX(-Math.PI / 2); wl.geometry.translate(-0.57, 0, 0)
    const wr = new THREE.Mesh(new THREE.PlaneGeometry(1.15, 0.34), birdMat)
    wr.geometry = wr.geometry.clone(); wr.geometry.rotateX(-Math.PI / 2); wr.geometry.translate(0.57, 0, 0)
    const bodyB = new THREE.Mesh(new THREE.SphereGeometry(0.16, 10, 8),
      new THREE.MeshStandardMaterial({ color: 0xe8edf2, roughness: 0.8 }))
    bodyB.scale.set(1, 0.8, 2.1)
    b.add(wl, wr, bodyB)
    b.userData = { wl, wr, r: 52 + rand() * 58, h: 34 + rand() * 30, a: rand() * 6.28,
      speed: (0.05 + rand() * 0.05) * (rand() > 0.5 ? 1 : -1), flap: 7 + rand() * 5, ph: rand() * 9 }
    birds.push(b); scene.add(b)
  }
}

/* chuva opcional */
let rain, rainOn = false
{
  const N = 5200, pts = new Float32Array(N * 3)
  for (let i = 0; i < N; i++) pts.set([(rand() - 0.5) * 190, rand() * 70, (rand() - 0.5) * 190], i * 3)
  const g = new THREE.BufferGeometry()
  g.setAttribute('position', new THREE.BufferAttribute(pts, 3))
  rain = new THREE.Points(g, new THREE.PointsMaterial({
    color: 0xbdd6e8, size: 0.14, transparent: true, opacity: 0.55, depthWrite: false }))
  rain.visible = false
  scene.add(rain)
}

/* ------------------------------------------- carregamento de modelos */
const draco = new DRACOLoader()
draco.setDecoderPath('https://www.gstatic.com/draco/versioned/decoders/1.5.7/')
const loader = new GLTFLoader()
loader.setDRACOLoader(draco)
const loadGLTF = (url) => new Promise((res, rej) => loader.load(url, res, undefined, rej))
const loadStatus = (txt, pct) => { $('load-status').textContent = txt; $('load-bar').style.width = pct + '%' }

const floorNodes = []
const screens = new Map()
const interiorLights = []
let buildingMixer, buildingActions = {}, logoMats = [], glassMats = [], lampMatsIndoor = []

function screenCanvas(title, subtitle) {
  const c = document.createElement('canvas'); c.width = 512; c.height = 288
  const g = c.getContext('2d')
  const grad = g.createLinearGradient(0, 0, 512, 288)
  grad.addColorStop(0, '#0a1e36'); grad.addColorStop(1, '#061222')
  g.fillStyle = grad; g.fillRect(0, 0, 512, 288)
  g.strokeStyle = 'rgba(212,175,95,.65)'; g.lineWidth = 3; g.strokeRect(10, 10, 492, 268)
  g.fillStyle = '#d4af5f'; g.font = '600 25px Georgia, serif'; g.textAlign = 'center'
  g.fillText('PALÁCIO QUANT AI', 256, 66)
  g.fillStyle = '#eef4fb'; g.font = '600 31px system-ui, sans-serif'
  g.fillText(title, 256, 138)
  g.fillStyle = '#9db4d0'; g.font = '20px system-ui, sans-serif'
  g.fillText(subtitle, 256, 182)
  g.fillStyle = '#7e93ad'; g.font = '16px system-ui, sans-serif'
  g.fillText('Aguardando dados do backend · SIMULAÇÃO', 256, 238)
  const tex = new THREE.CanvasTexture(c)
  tex.colorSpace = THREE.SRGBColorSpace
  tex.anisotropy = 4
  return tex
}
function applyScreenPlaceholders(root) {
  root.traverse((o) => {
    if (!o.isMesh || !/^screen_/.test(o.name) || /_frame$/.test(o.name)) return
    const key = o.name.replace('screen_', '')
    const dept = key.match(/^dept0(\d)$/)
    const title = dept ? DEPT_NAMES[+dept[1] - 1].toUpperCase()
      : key === 'meeting' ? 'SALA DE REUNIÃO'
      : key === 'recepcao' ? 'RECEPÇÃO' : key === 'lobby' ? 'LOBBY'
      : key === 'descanso' ? 'ÁREA DE DESCANSO' : key.toUpperCase()
    o.material = new THREE.MeshBasicMaterial({ map: screenCanvas(title, 'Painel operacional') })
    if (!screens.has(o.name)) screens.set(o.name, [])
    screens.get(o.name).push(o)
  })
}
function textSign(text, w, h, opts = {}) {
  const c = document.createElement('canvas'); c.width = 1024; c.height = Math.round(1024 * h / w)
  const g = c.getContext('2d')
  g.clearRect(0, 0, c.width, c.height)
  g.textAlign = 'center'; g.textBaseline = 'middle'
  g.font = `${opts.weight || 500} ${opts.size || Math.round(c.height * 0.6)}px Georgia, serif`
  g.shadowColor = 'rgba(243,216,148,.9)'; g.shadowBlur = 26
  g.fillStyle = opts.color || '#f3d894'
  g.fillText(text, c.width / 2, c.height / 2)
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8
  const mat = new THREE.MeshBasicMaterial({ map: tex, transparent: true, side: THREE.DoubleSide, depthWrite: false })
  logoMats.push(mat)
  return new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat)
}

async function buildBuilding() {
  loadStatus('Erguendo a sede de seis andares…', 22)
  const gltf = await loadGLTF('../assets/building/building-completo.gltf')
  const root = gltf.scene
  root.traverse((o) => {
    if (/^floor-0\d$/.test(o.name)) floorNodes[+o.name.slice(-1) - 1] = o
    if (o.name === 'landscape') o.visible = false // a ilha substitui o gramado retangular
    if (o.isMesh) {
      o.castShadow = true; o.receiveShadow = true
      const m = o.material
      if (m && m.transparent && /vidro|glass/i.test(o.name + (m.name || ''))) {
        m.roughness = 0.04; m.metalness = 0.2; m.envMapIntensity = 2.3; if (m.color) m.color.set(0xcfe2ec)
        if (!glassMats.includes(m)) glassMats.push(m)
      }
      if (m && m.isMeshStandardMaterial && !m.transparent) { m.envMapIntensity = 0.85 }
      if (/^luminaria/.test(o.name) && m && 'emissive' in m) {
        m.emissive = new THREE.Color(0xffe6b8); m.emissiveIntensity = 0.25
        if (!lampMatsIndoor.includes(m)) lampMatsIndoor.push(m)
      }
    }
  })
  applyScreenPlaceholders(root)
  scene.add(root)
  buildingMixer = new THREE.AnimationMixer(root)
  for (const clip of gltf.animations) buildingActions[clip.name] = buildingMixer.clipAction(clip)

  // marquise, logotipo iluminado e jardins verticais
  const canopy = new THREE.Mesh(new THREE.BoxGeometry(11, 0.28, 4.6),
    new THREE.MeshStandardMaterial({ color: 0x232a33, metalness: 0.85, roughness: 0.3 }))
  canopy.position.set(0, 3.65, 10.1); canopy.castShadow = true; scene.add(canopy)
  for (const x of [-5, 5]) {
    const col = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.14, 3.6, 12), goldMat)
    col.position.set(x, 1.8, 12); col.castShadow = true; scene.add(col)
  }
  const signPanel = new THREE.Mesh(new THREE.BoxGeometry(14.2, 1.45, 0.18),
    new THREE.MeshStandardMaterial({ color: 0x141c26, metalness: 0.7, roughness: 0.35 }))
  signPanel.position.set(0, 22.35, 8.42); signPanel.castShadow = true; scene.add(signPanel)
  const sign = textSign('PALÁCIO QUANT AI', 13.5, 1.15)
  sign.position.set(0, 22.35, 8.56); scene.add(sign)
  const signEntry = textSign('PALÁCIO QUANT AI', 6.4, 0.55)
  signEntry.position.set(0, 4.25, 10.15); scene.add(signEntry)
  const leafMat = addWind(new THREE.MeshStandardMaterial({ color: 0x2f6b34, roughness: 0.95, flatShading: true }), 0.006)
  const blobGeo = new THREE.IcosahedronGeometry(0.42, 1)
  const garden = new THREE.InstancedMesh(blobGeo, leafMat, 420)
  const dummy = new THREE.Object3D(), col = new THREE.Color()
  let gi = 0
  for (const sideX of [-12.35, 12.35]) for (let i = 0; i < 210; i++) {
    dummy.position.set(sideX, 0.7 + rand() * 19.4, -7.4 + rand() * 14.8)
    dummy.rotation.set(rand() * 3, rand() * 3, rand() * 3)
    dummy.scale.set(0.55, 0.8 + rand() * 0.9, 0.8 + rand() * 0.9)
    dummy.updateMatrix(); garden.setMatrixAt(gi, dummy.matrix)
    garden.setColorAt(gi++, col.setHSL(0.32 + rand() * 0.05, 0.5, 0.2 + rand() * 0.15))
  }
  garden.castShadow = true
  scene.add(garden)
  // cobertura executiva: piscina de borda infinita
  const deckMat = new THREE.MeshStandardMaterial({ map: woodTex, bumpMap: woodTex, bumpScale: 0.3, roughness: 0.7 })
  deckMat.name = 'real-wood'
  const deck = new THREE.Mesh(new THREE.BoxGeometry(11.4, 0.32, 6.6), deckMat)
  deck.position.set(0, 20.72, -3.2); deck.castShadow = deck.receiveShadow = true; scene.add(deck)
  const poolTex = detailTex.clone(); poolTex.repeat.set(3, 2); poolTex.needsUpdate = true
  window.__poolTex = poolTex
  const poolWater = new THREE.Mesh(new THREE.PlaneGeometry(9.6, 4.9),
    new THREE.MeshPhysicalMaterial({ color: 0x27b6c9, map: poolTex, roughness: 0.04, transparent: true, opacity: 0.92, envMapIntensity: 1.6 }))
  poolWater.rotation.x = -Math.PI / 2; poolWater.position.set(0, 21.02, -3.2)
  poolWater.name = 'poolWater'; scene.add(poolWater)
  const poolGlass = new THREE.Mesh(new THREE.BoxGeometry(9.8, 0.85, 0.08),
    new THREE.MeshPhysicalMaterial({ color: 0xbfe6ef, roughness: 0.05, transparent: true, opacity: 0.35 }))
  poolGlass.position.set(0, 20.85, -0.68); scene.add(poolGlass)
  for (const x of [-4.2, -2.6, 2.6, 4.2]) {
    const lounger = new THREE.Mesh(new THREE.BoxGeometry(0.75, 0.32, 2.0), marbleMat)
    lounger.position.set(x, 21.05, 0.6); lounger.rotation.x = -0.18; lounger.castShadow = true; scene.add(lounger)
  }
  // luz interna por andar (acende ao entardecer)
  for (let f = 0; f < 6; f++) {
    const pl = new THREE.PointLight(0xffdfae, 0, 30, 1.6)
    pl.position.set(0, f * FH + 2.7, 0)
    scene.add(pl); interiorLights.push(pl)
  }
  return root
}

/* ------------------------------------------------------ funcionários */
const people = []
const peopleByAgent = new Map()
const WS = [[-8.5, -4.5], [-5, -4.5], [-8.5, 4.5], [-5, 4.5], [8.5, -4.5], [5, -4.5], [8.5, 4.5], [5, 4.5]]
const outfitCache = {}, hairCache = {}
function labelSprite(text, gold = false) {
  const c = document.createElement('canvas'); c.width = 384; c.height = 96
  const g = c.getContext('2d')
  g.fillStyle = 'rgba(6,16,30,.72)'
  g.beginPath(); g.roundRect(52, 14, 280, 62, 31); g.fill()
  g.strokeStyle = gold ? '#d4af5f' : 'rgba(255,255,255,.35)'; g.lineWidth = 3; g.stroke()
  g.fillStyle = gold ? '#f3d894' : '#eef4fb'; g.font = '600 34px system-ui, sans-serif'
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, 192, 47)
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false }))
  s.scale.set(1.9, 0.475, 1); s.position.y = 2.12; s.visible = false
  return s
}
async function addPerson({ outfit, hair, skin, pos, rotY, clip, parent, name, gold = false, scale = 1 }) {
  if (!outfitCache[outfit]) outfitCache[outfit] = await loadGLTF('../' + outfit)
  const base = outfitCache[outfit]
  const model = SkeletonUtils.clone(base.scene)
  model.traverse((o) => {
    if (o.isMesh) {
      o.castShadow = true
      if (o.material && /superhero|skin/i.test(o.material.name || '')) {
        o.material = o.material.clone(); o.material.color = new THREE.Color(skin)
      }
    }
  })
  if (hair) {
    if (!hairCache[hair]) hairCache[hair] = await loadGLTF('../' + hair)
    const hairClone = SkeletonUtils.clone(hairCache[hair].scene)
    const bones = {}
    model.traverse((o) => { if (o.isBone) bones[o.name] = o })
    hairClone.traverse((o) => {
      if (o.isSkinnedMesh && o.skeleton)
        o.bind(new THREE.Skeleton(o.skeleton.bones.map((b) => bones[b.name] || b), o.skeleton.boneInverses), o.matrixWorld)
      if (o.isMesh && o.material) { o.material = o.material.clone(); o.material.color = new THREE.Color(0x241610) }
    })
    model.add(hairClone)
  }
  model.position.copy(pos); model.rotation.y = rotY; model.scale.setScalar(scale)
  const label = labelSprite(name, gold)
  model.add(label)
  parent.add(model)
  const mixer = new THREE.AnimationMixer(model)
  const actions = {}
  for (const c of base.animations) actions[c.name] = mixer.clipAction(c)
  const person = { name, model, mixer, actions, label, parent, home: pos.clone(), homeRot: rotY,
    current: null, busy: false, phase: rand() * 20 }
  playClip(person, clip)
  people.push(person)
  return person
}
function playClip(person, name, { once = false, fade = 0.45 } = {}) {
  const next = person.actions[name]
  if (!next || person.current === next) return next
  next.reset()
  next.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat)
  next.clampWhenFinished = once
  next.enabled = true
  if (person.current) person.current.crossFadeTo(next, fade, false)
  next.play()
  person.current = next
  person.currentName = name
  return next
}
const clipDur = (person, name) => person.actions[name]?.getClip().duration || 1
const wait = (s) => new Promise((r) => setTimeout(r, s * 1000))
async function walkTo(person, target, rotY, speed = 1.3) {
  const from = person.model.position.clone()
  const dist = from.distanceTo(target)
  if (dist < 0.05) { person.model.rotation.y = rotY; return }
  playClip(person, person.actions.Walk_Formal_Loop ? 'Walk_Formal_Loop' : 'Walk_Loop', { fade: 0.3 })
  const face = Math.atan2(target.x - from.x, target.z - from.z)
  const t0 = performance.now(), dur = dist / speed * 1000
  await new Promise((resolve) => {
    const step = () => {
      const k = clamp((performance.now() - t0) / dur, 0, 1)
      person.model.position.lerpVectors(from, target, k)
      let d = face - person.model.rotation.y
      while (d > Math.PI) d -= Math.PI * 2
      while (d < -Math.PI) d += Math.PI * 2
      person.model.rotation.y += d * 0.16
      if (k < 1 && !person.interrupted) requestAnimationFrame(step); else resolve()
    }
    step()
  })
  person.model.rotation.y = rotY
}
async function stroll(person) {
  // levanta, caminha pelo corredor do andar, conversa e volta à mesa
  if (person.busy) return
  person.busy = true
  try {
    playClip(person, 'Sitting_Exit', { once: true }); await wait(clipDur(person, 'Sitting_Exit') * 0.92)
    const home = person.home
    const corridor = new THREE.Vector3(home.x, 0, 0)
    await walkTo(person, corridor, home.z < 0 ? 0 : Math.PI)
    const chatX = clamp(home.x + (rand() > 0.5 ? 3.4 : -3.4), -9.5, 9.5)
    await walkTo(person, new THREE.Vector3(chatX, 0, 0), chatX > home.x ? Math.PI / 2 : -Math.PI / 2)
    playClip(person, 'Idle_Talking_Loop'); await wait(3.5 + rand() * 4)
    await walkTo(person, corridor, home.z < 0 ? Math.PI : 0)
    await walkTo(person, home, person.homeRot)
    playClip(person, 'Sitting_Enter', { once: true }); await wait(clipDur(person, 'Sitting_Enter') * 0.92)
    playClip(person, rand() > 0.5 ? 'Sitting_Talking_Loop' : 'Sitting_Idle_Loop')
  } finally { person.busy = false }
}
async function buildPeople() {
  loadStatus('Recebendo os 24 funcionários…', 48)
  const data = await (await fetch('../assets/characters/employees.json')).json()
  const deptCount = {}
  for (const e of data.employees) {
    const floor = DEPT_FLOOR[e.department]
    const idx = deptCount[e.department] = (deptCount[e.department] || 0)
    deptCount[e.department]++
    const [x, z] = WS[idx % WS.length]
    const pos = z < 0 ? new THREE.Vector3(x, 0, z + 0.62) : new THREE.Vector3(x, 0, z - 0.62)
    const person = await addPerson({
      outfit: e.outfit_file, hair: e.hair_file, skin: e.skin_tone, pos,
      rotY: z < 0 ? Math.PI : 0, clip: idx % 2 ? 'Sitting_Idle_Loop' : 'Sitting_Talking_Loop',
      parent: floorNodes[floor - 1] || scene, name: e.agent,
      gold: e.agent === 'MAGNUS', scale: e.agent === 'MAGNUS' ? 1.05 : 1,
    })
    person.agent = e.agent; person.agentId = e.agent_id; person.floor = floor; person.role = e.role
    peopleByAgent.set(e.agent_id, person)
    peopleByAgent.set(e.agent.toLowerCase(), person)
  }
  const rec = await addPerson({
    outfit: data.receptionist.outfit_file, hair: data.receptionist.hair_file, skin: '#C68642',
    pos: new THREE.Vector3(0, 0, 6.7), rotY: Math.PI, clip: 'Idle_Talking_Loop',
    parent: floorNodes[0] || scene, name: 'RECEPÇÃO',
  })
  rec.agent = 'RECEPCIONISTA'; rec.floor = 1
  peopleByAgent.set('recepcionista', rec)
}

/* ---------------------------------------------------------- veículos */
const vehicles = []
const CAR_DEFS = [
  { type: 'sports', color: 0x8c1420, name: 'Superesportivo' },
  { type: 'suv', color: 0x14181f, name: 'SUV premium' },
  { type: 'sedan', color: 0xd8dde2, name: 'Sedã executivo' },
  { type: 'suv', color: 0x1d3a5f, name: 'SUV executivo' },
  { type: 'sports', color: 0xd4af5f, name: 'Superesportivo dourado' },
  { type: 'sedan', color: 0x2c2f36, name: 'Sedã elétrico' },
]
/* carro procedural detalhado: carroceria extrudada com bevel, cabine de vidro,
   rodas com raios, grade, espelhos, escapamento e acabamentos cromados */
function buildCar(def) {
  const car = new THREE.Group()
  const paint = new THREE.MeshPhysicalMaterial({ color: def.color, metalness: 0.35, roughness: 0.34,
    clearcoat: 1, clearcoatRoughness: 0.07, envMapIntensity: 1.7 })
  const glass = new THREE.MeshPhysicalMaterial({ color: 0x1b364c, metalness: 0.25, roughness: 0.05, envMapIntensity: 2.1 })
  const chrome = new THREE.MeshStandardMaterial({ color: 0xd9dee4, metalness: 1, roughness: 0.16, envMapIntensity: 1.5 })
  const trim = new THREE.MeshStandardMaterial({ color: 0x14161a, roughness: 0.72, metalness: 0.3 })
  const T = {
    sports: { L: 2.42, W: 1.94, body: [[-2.42,.3],[-2.44,.62],[-1.9,.76],[-0.6,.8],[0.9,.74],[1.9,.62],[2.44,.42],[2.42,.28]],
      cabin: [[-1.28,.76],[-0.72,1.1],[0.42,1.13],[1.32,.78]], wheelR: 0.35, wheelZ: 1.58, headY: 0.58 },
    sedan: { L: 2.38, W: 1.86, body: [[-2.38,.32],[-2.4,.82],[-1.7,.9],[0.55,.86],[1.7,.74],[2.36,.56],[2.38,.3]],
      cabin: [[-1.42,.86],[-0.92,1.34],[0.42,1.38],[1.22,.88]], wheelR: 0.36, wheelZ: 1.5, headY: 0.72 },
    suv: { L: 2.36, W: 1.96, body: [[-2.36,.36],[-2.38,1.02],[-1.2,1.06],[1.15,1.02],[2.05,.92],[2.38,.66],[2.36,.34]],
      cabin: [[-1.82,1.0],[-1.68,1.66],[0.68,1.7],[1.42,1.02]], wheelR: 0.43, wheelZ: 1.52, headY: 0.88 },
  }[def.type]
  const extrudeProfile = (pts, width, bevel) => {
    const shape = new THREE.Shape()
    shape.moveTo(pts[0][0], pts[0][1])
    for (let i = 1; i < pts.length; i++) {
      const [x, y] = pts[i], [px, py] = pts[i - 1]
      shape.quadraticCurveTo(px + (x - px) * 0.72, py + (y - py) * 0.72, x, y)
    }
    shape.lineTo(pts[0][0], pts[0][1] - 0.06)
    const geo = new THREE.ExtrudeGeometry(shape, { depth: width - bevel * 2, bevelEnabled: true,
      bevelThickness: bevel, bevelSize: bevel * 0.92, bevelSegments: 4, curveSegments: 10 })
    geo.translate(0, 0, -(width - bevel * 2) / 2)
    geo.rotateY(-Math.PI / 2) // comprimento -> +Z (frente), largura -> X
    return geo
  }
  const body = new THREE.Mesh(extrudeProfile(T.body, T.W, 0.14), paint)
  const cabin = new THREE.Mesh(extrudeProfile(T.cabin, T.W - 0.3, 0.13), glass)
  car.add(body, cabin)
  const roofY = Math.max(...T.cabin.map((p) => p[1]))
  const roof = new THREE.Mesh(new THREE.BoxGeometry(T.W - 0.46, 0.09, def.type === 'suv' ? 2.15 : 1.35), paint)
  roof.position.set(0, roofY + 0.015, def.type === 'suv' ? -0.5 : -0.22)
  car.add(roof)
  for (const sx of [-1, 1]) {
    const belt = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.045, 3.6), chrome)
    belt.position.set(sx * (T.W / 2 + 0.01), T.body[2][1] - 0.05, -0.1); car.add(belt)
    for (const pz of [T.cabin[0][0] + 0.12, T.cabin[2][0] + 0.1]) {
      const pillar = new THREE.Mesh(new THREE.BoxGeometry(0.07, roofY - T.cabin[0][1] + 0.1, 0.11), paint)
      pillar.position.set(sx * (T.W / 2 - 0.17), (roofY + T.cabin[0][1]) / 2, pz)
      pillar.rotation.x = pz < 0 ? 0.42 : -0.5
      car.add(pillar)
    }
  }
  if (def.type === 'suv') for (const sx of [-0.72, 0.72]) {
    const rail = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.06, 2.0), chrome)
    rail.position.set(sx, roofY + 0.09, -0.5); car.add(rail)
  }
  if (def.type === 'sports') {
    const wing = new THREE.Mesh(new THREE.BoxGeometry(1.72, 0.055, 0.34), trim)
    wing.position.set(0, 0.94, -2.28); wing.rotation.x = -0.1; car.add(wing)
    for (const sx of [-0.62, 0.62]) {
      const strut = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.24, 0.07), trim)
      strut.position.set(sx, 0.8, -2.28); car.add(strut)
    }
  }
  // grade, para-choques, escapamento, placa, espelhos, maçanetas
  const grille = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.3, 0.07), trim)
  grille.position.set(0, T.headY - 0.2, T.L - 0.01); car.add(grille)
  const grilleBar = new THREE.Mesh(new THREE.BoxGeometry(1.18, 0.05, 0.08), chrome)
  grilleBar.position.set(0, T.headY - 0.08, T.L); car.add(grilleBar)
  const intake = new THREE.Mesh(new THREE.BoxGeometry(1.66, 0.17, 0.06), trim)
  intake.position.set(0, 0.34, T.L - 0.03); car.add(intake)
  const plate = new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.15, 0.03),
    new THREE.MeshStandardMaterial({ color: 0xf2f4f6, roughness: 0.5 }))
  plate.position.set(0, 0.56, -T.L - 0.015); car.add(plate)
  for (const sx of [-0.58, 0.58]) {
    const exhaust = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.055, 0.16, 14), chrome)
    exhaust.rotation.x = Math.PI / 2; exhaust.position.set(sx, 0.3, -T.L - 0.03); car.add(exhaust)
    const mirror = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.11, 0.09), paint)
    mirror.position.set(sx * 1.72, T.cabin[1][1] - 0.16, T.cabin[2][0] + 0.34); car.add(mirror)
    for (const hz of [-0.72, 0.28]) {
      const handle = new THREE.Mesh(new THREE.BoxGeometry(0.025, 0.035, 0.24), chrome)
      handle.position.set(sx * 1.62, T.body[2][1] - 0.14, hz); car.add(handle)
    }
    const skirt = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.14, 2.1), trim)
    skirt.position.set(sx * 1.6, 0.3, 0); car.add(skirt)
  }
  // rodas com pneu, aro e raios + arcos
  const wheels = []
  const tireMat = new THREE.MeshStandardMaterial({ color: 0x141518, roughness: 0.96 })
  const rimMat = new THREE.MeshStandardMaterial({ color: 0xb9c0c8, metalness: 1, roughness: 0.28, envMapIntensity: 1.4 })
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    const wheel = new THREE.Group()
    const tire = new THREE.Mesh(new THREE.CylinderGeometry(T.wheelR, T.wheelR, 0.27, 30), tireMat)
    tire.rotation.z = Math.PI / 2; wheel.add(tire)
    const rim = new THREE.Mesh(new THREE.CylinderGeometry(T.wheelR * 0.6, T.wheelR * 0.6, 0.285, 24), rimMat)
    rim.rotation.z = Math.PI / 2; wheel.add(rim)
    for (let k = 0; k < 5; k++) {
      const spoke = new THREE.Mesh(new THREE.BoxGeometry(0.3, T.wheelR * 1.02, 0.085), trim)
      spoke.rotation.x = (k / 5) * Math.PI; wheel.add(spoke)
    }
    const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.31, 14), chrome)
    hub.rotation.z = Math.PI / 2; wheel.add(hub)
    wheel.position.set(sx * (T.W / 2 - 0.1), T.wheelR, sz * T.wheelZ)
    car.add(wheel); wheels.push(wheel)
    const arch = new THREE.Mesh(new THREE.TorusGeometry(T.wheelR + 0.09, 0.055, 8, 22, Math.PI), trim)
    arch.rotation.y = Math.PI / 2
    arch.position.set(sx * (T.W / 2 + 0.015), T.wheelR + 0.02, sz * T.wheelZ)
    car.add(arch)
  }
  car.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true } })
  return { car, wheels, headY: T.headY, frontZ: T.L }
}
async function buildVehicles() {
  loadStatus('Preparando a frota executiva…', 72)
  for (let i = 0; i < CAR_DEFS.length; i++) {
    const def = CAR_DEFS[i]
    const { car, wheels, headY, frontZ } = buildCar(def)
    const group = new THREE.Group(); group.add(car)
    // faróis, lanternas e setas funcionais
    const headMat = new THREE.MeshStandardMaterial({ color: 0xfff6da, emissive: 0xffe9b0, emissiveIntensity: 0.4 })
    const tailMat = new THREE.MeshStandardMaterial({ color: 0x7a0d16, emissive: 0xd21f2c, emissiveIntensity: 0.5 })
    const blinkMat = new THREE.MeshStandardMaterial({ color: 0xcc7a1a, emissive: 0xff9a1f, emissiveIntensity: 0 })
    for (const sx of [-0.64, 0.64]) {
      const hl = new THREE.Mesh(new THREE.SphereGeometry(0.14, 14, 10), headMat)
      hl.scale.set(1.5, 0.55, 0.45); hl.position.set(sx, headY, frontZ - 0.04); group.add(hl)
      const tl = new THREE.Mesh(new THREE.BoxGeometry(0.52, 0.1, 0.05), tailMat)
      tl.position.set(sx, headY + 0.14, -frontZ - 0.02); group.add(tl)
      const bl = new THREE.Mesh(new THREE.SphereGeometry(0.07, 10, 8), blinkMat)
      bl.position.set(sx * 1.24, headY - 0.04, frontZ - 0.12); group.add(bl)
    }
    const tailBar = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.045, 0.04), tailMat)
    tailBar.position.set(0, headY + 0.14, -frontZ - 0.02); group.add(tailBar)
    const beam = new THREE.SpotLight(0xffe9b0, 0, 34, 0.46, 0.55, 1.2)
    beam.position.set(0, headY, frontZ)
    beam.target.position.set(0, 0, 18)
    group.add(beam, beam.target)
    scene.add(group)
    vehicles.push({ group, wheels, headMat, tailMat, blinkMat, beam, name: def.name,
      t: i / CAR_DEFS.length, speed: 0.0115 + (i % 3) * 0.0016, phase: rand() * 9, hero: i === 0 })
  }
}
function updateVehicles(dt, time, night) {
  for (const v of vehicles) {
    if (v.parked) continue
    v.t = (v.t + v.speed * dt * (v.slow ? 0.25 : 1)) % 1
    const p = roadCurve.getPointAt(v.t), tan = roadCurve.getTangentAt(v.t)
    const y = Math.max(terrainHeight(p.x, p.z), 0)
    v.group.position.set(p.x, y + 0.02 + Math.sin(time * 9 + v.phase) * 0.012, p.z)
    const look = p.clone().add(tan); look.y = v.group.position.y
    v.group.lookAt(look)
    v.group.rotation.z = Math.sin(time * 7 + v.phase) * 0.006
    const spin = dt * v.speed * 340
    for (const w of v.wheels) w.rotation.x += spin
    const turning = Math.abs(tan.x) > 0.72
    v.blinkMat.emissiveIntensity = turning && Math.sin(time * 7) > 0 ? 2.4 : 0
    v.headMat.emissiveIntensity = 0.4 + night * 3.2
    v.tailMat.emissiveIntensity = 0.5 + night * 2.2 + (v.slow ? 1.6 : 0)
    v.beam.intensity = night * 160
  }
}

/* ------------------------------------------- dia e noite (Brasília) */
let timeMode = params.get('hora') ? 'fixo' : 'auto'
let fixedHour = parseFloat(params.get('hora') || '10.5')
let nightFactor = 0
function brasiliaHour() {
  const parts = new Intl.DateTimeFormat('pt-BR', { timeZone: 'America/Sao_Paulo', hour: 'numeric', minute: 'numeric', hour12: false })
    .formatToParts(new Date())
  const h = +parts.find((p) => p.type === 'hour').value % 24
  const m = +parts.find((p) => p.type === 'minute').value
  return h + m / 60
}
const PALETTES = {
  day: { top: 0x1e5da6, horizon: 0xa9cde8, sun: 0xfff2dd, hemi: 0.66, sunI: 2.35, fog: 0xb4d2e8, exposure: 0.9 },
  sunset: { top: 0x2e4a78, horizon: 0xe08d54, sun: 0xffb36b, hemi: 0.5, sunI: 1.8, fog: 0xdda27c, exposure: 0.94 },
  night: { top: 0x030c1a, horizon: 0x0d2036, sun: 0x9db8e8, hemi: 0.18, sunI: 0.1, fog: 0x081626, exposure: 0.84 },
}
function applyTimeOfDay() {
  const hour = timeMode === 'auto' ? brasiliaHour() : fixedHour
  const elev = Math.sin(((hour - 6) / 12) * Math.PI) // -1..1
  const azim = ((hour - 6) / 12) * Math.PI
  const sunDir = new THREE.Vector3(Math.cos(azim) * 0.85, Math.max(elev, -0.25), 0.45).normalize()
  nightFactor = smooth(clamp((0.12 - elev) / 0.34, 0, 1))
  const sunsetFactor = clamp(1 - Math.abs(elev) / 0.34, 0, 1) * (1 - nightFactor)
  const mix3 = (key) => {
    const c = new THREE.Color(PALETTES.day[key])
    c.lerp(new THREE.Color(PALETTES.sunset[key]), sunsetFactor)
    c.lerp(new THREE.Color(PALETTES.night[key]), nightFactor)
    return c
  }
  skyUniforms.topColor.value.copy(mix3('top'))
  skyUniforms.horizonColor.value.copy(mix3('horizon'))
  skyUniforms.sunDir.value.copy(sunDir)
  skyUniforms.sunColor.value.copy(mix3('sun'))
  skyUniforms.sunI.value = 1 - nightFactor * 0.92
  scene.fog.color.copy(mix3('fog'))
  scene.fog.near = rainOn ? 60 : 180
  scene.fog.far = rainOn ? 420 : 900
  hemi.intensity = lerp(lerp(PALETTES.day.hemi, PALETTES.sunset.hemi, sunsetFactor), PALETTES.night.hemi, nightFactor)
  sun.intensity = lerp(lerp(PALETTES.day.sunI, PALETTES.sunset.sunI, sunsetFactor), PALETTES.night.sunI, nightFactor)
  sun.color.copy(mix3('sun'))
  sun.position.copy(sunDir).multiplyScalar(190)
  moon.intensity = nightFactor * 0.5
  renderer.toneMappingExposure = lerp(PALETTES.day.exposure, PALETTES.night.exposure, nightFactor)
  stars.material.opacity = nightFactor * 0.95
  clouds.children.forEach((c) => { c.material.opacity = (0.17 + nightFactor * -0.09) })
  oceanUniforms.uSunDir.value.copy(sunDir)
  oceanUniforms.uSunColor.value.copy(mix3('sun'))
  oceanUniforms.uSky.value.copy(mix3('horizon'))
  oceanUniforms.uNight.value = Math.pow(nightFactor, 1.5)
  for (const pl of interiorLights) pl.intensity = nightFactor * 34 + sunsetFactor * 12
  for (const m of lampHeads) m.emissiveIntensity = nightFactor * 3.4
  for (const m of lampMatsIndoor) m.emissiveIntensity = 0.25 + nightFactor * 1.5
  for (const m of logoMats) m.opacity = 0.72 + nightFactor * 0.28
  for (const m of glassMats) if (m.transparent) m.opacity = lerp(0.27, 0.18, nightFactor)
  scene.environmentIntensity = lerp(0.46, 0.16, nightFactor)
}

/* ------------------------------------------------------- qualidade */
const QUALITY = {
  baixa: { pr: 1, shadow: 1024, veg: 0.42, shadows: true },
  media: { pr: 1.5, shadow: 2048, veg: 0.68, shadows: true },
  alta: { pr: 2, shadow: 2048, veg: 1, shadows: true },
  ultra: { pr: 2.5, shadow: 4096, veg: 1, shadows: true },
}
let qualityName = params.get('qualidade') || 'auto'
let effectiveQuality = 'alta'
const instancedMax = new Map()
function applyQuality(name) {
  effectiveQuality = name
  const q = QUALITY[name]
  postEnabled = name !== 'baixa'
  bloomPass.strength = name === 'ultra' ? 0.34 : name === 'alta' ? 0.28 : 0.22
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, q.pr))
  renderer.shadowMap.enabled = q.shadows
  if (sun.shadow.mapSize.x !== q.shadow) {
    sun.shadow.mapSize.set(q.shadow, q.shadow)
    if (sun.shadow.map) { sun.shadow.map.dispose(); sun.shadow.map = null }
  }
  scene.traverse((o) => {
    if (o.isInstancedMesh && o.name !== 'road-dashes') {
      o.frustumCulled = false
      if (!instancedMax.has(o)) instancedMax.set(o, o.count)
      o.count = Math.max(1, Math.floor(instancedMax.get(o) * q.veg))
    }
  })
  for (const p of people) p.model.traverse((o) => { if (o.isMesh) o.castShadow = name !== 'baixa' })
  resize()
}

/* ------------------------------------------------ câmera e sequências */
let flight = null, introState = null, sequenceToken = 0
function flyTo(pos, target, dur = 2.6) {
  flight = { fromP: camera.position.clone(), toP: pos.clone(), fromT: controls.target.clone(),
    toT: target.clone(), t: 0, dur }
  return new Promise((r) => { flight.resolve = r })
}
function toast(msg) {
  const el = $('toast'); el.textContent = msg; el.classList.add('on')
  clearTimeout(toast._t); toast._t = setTimeout(() => el.classList.remove('on'), 3400)
}
function caption(kicker, line) {
  const el = $('caption')
  if (!line) { el.classList.remove('on'); return }
  el.querySelector('.kicker').textContent = kicker
  el.querySelector('.line').textContent = line
  el.classList.add('on')
}
let separation = 0, roofNode = null, roofExtras = []
function applySeparation(t) {
  separation = t
  floorNodes.forEach((node, i) => { if (node) node.position.y = i * FH + i * 2.4 * t })
  if (roofNode) roofNode.position.y = 20.4 + 6 * 2.4 * t
  for (const o of roofExtras) o.position.y = o.userData.baseY + 6 * 2.4 * t
  $('separate').value = Math.round(t * 100)
}
let sepTarget = 0
function playBuilding(name) {
  const a = buildingActions[name]
  if (!a) return
  a.reset().setLoop(THREE.LoopOnce); a.clampWhenFinished = true; a.play()
}
const VIEWS = {
  ilha: [new THREE.Vector3(86, 46, 118), new THREE.Vector3(0, 8, 0)],
  sede: [new THREE.Vector3(38, 20, 52), new THREE.Vector3(0, 9, 4)],
  marina: [new THREE.Vector3(46, 14, 92), new THREE.Vector3(72, 2, 70)],
  heliponto: [new THREE.Vector3(30, 18, 58), new THREE.Vector3(50, 4, 30)],
  cobertura: [new THREE.Vector3(20, 30, 26), new THREE.Vector3(0, 20.6, -2)],
  veiculos: [new THREE.Vector3(0, 11, 49), new THREE.Vector3(2, 1, 27)],
  funcionarios: [new THREE.Vector3(13, 16.5, 15), new THREE.Vector3(-3, 14.6, 0)],
}
function goFloor(n) {
  sepTarget = 0.34
  const y = (n - 1) * FH + (n - 1) * 2.4 * 0.34
  flyTo(new THREE.Vector3(10.5, y + 3.0, 25), new THREE.Vector3(-1.5, y + 1.2, 0), 2.8)
  caption(`${n}º andar`, DEPT_NAMES[n - 1])
  setTimeout(() => caption('', ''), 3600)
  document.querySelectorAll('#side [data-floor]').forEach((b) =>
    b.classList.toggle('active', +b.dataset.floor === n))
}
const INTRO = [
  { t: 0, p: [210, 26, 260], tg: [0, 10, 0], k: 'Oceano Atlântico', l: 'Uma ilha que não aparece nos mapas.' },
  { t: 7, p: [118, 34, 148], tg: [0, 12, 0], k: 'Aproximação', l: 'Vegetação intocada. Nenhum vizinho.' },
  { t: 13, p: [52, 13, 74], tg: [0, 11, 6], k: 'Secret Island', l: 'Atravessando a mata tropical…' },
  { t: 19, p: [34, 17, 54], tg: [0, 11, 2], k: 'Palácio Quant AI', l: 'A sede se revela.' },
  { t: 25, p: [15, 5.5, 46], tg: [0, 2.2, 26], k: 'Chegada executiva', l: 'A frota circula pela ilha.' },
  { t: 30, p: [7.5, 2.6, 25], tg: [0, 2, 10], k: 'Recepção', l: 'Portas automáticas, mármore e luz.' },
  { t: 35, p: [21, 6, 17], tg: [12, 7, 0], k: 'Elevador panorâmico', l: 'Seis departamentos, um só palácio.' },
  { t: 40, p: [19, 21, 19], tg: [0, 15, 0], k: 'Conselho Executivo', l: 'MAGNUS e os 24 agentes.' },
  { t: 45, p: [24, 30, 30], tg: [0, 20.4, -2], k: 'Cobertura', l: 'Piscina de borda infinita sobre o oceano.' },
  { t: 50, p: [58, 34, 82], tg: [0, 10, 4], k: 'Bem-vindo', l: 'A ilha é sua para explorar.' },
]
const INTRO_DUR = 54
let visitor = null
function startIntro() {
  sequenceToken++
  introState = { t: 0, fired: new Set() }
  flight = null; sepTarget = 0
  controls.enabled = false
  $('skip').classList.add('on')
  // sincroniza o carro principal para chegar à recepção por volta de 25 s
  vehicles.forEach((v, i) => { v.t = (1 - v.speed * 25 + i * 0.16) % 1; v.slow = false })
  if (visitor && !visitor.busy) {
    visitor.model.position.set(3.2, 0, 27.5); visitor.model.rotation.y = Math.PI
    playClip(visitor, 'Idle_Loop')
  }
}
function endIntro(skipped = false) {
  introState = null
  controls.enabled = true
  $('skip').classList.remove('on')
  $('intro-progress').style.width = '0'
  caption('', '')
  if (skipped) flyTo(VIEWS.sede[0], VIEWS.sede[1], 2.2)
  else toast('Controle liberado — arraste para girar, role para aproximar.')
}
function updateIntro(dt) {
  if (!introState) return
  introState.t += dt
  const t = introState.t
  $('intro-progress').style.width = clamp(t / INTRO_DUR * 100, 0, 100) + '%'
  let a = INTRO[0], b = INTRO[INTRO.length - 1]
  for (let i = 0; i < INTRO.length - 1; i++)
    if (t >= INTRO[i].t && t <= INTRO[i + 1].t) { a = INTRO[i]; b = INTRO[i + 1]; break }
  const k = smooth(clamp((t - a.t) / Math.max(b.t - a.t, 0.01), 0, 1))
  camera.position.set(lerp(a.p[0], b.p[0], k), lerp(a.p[1], b.p[1], k), lerp(a.p[2], b.p[2], k))
  controls.target.set(lerp(a.tg[0], b.tg[0], k), lerp(a.tg[1], b.tg[1], k), lerp(a.tg[2], b.tg[2], k))
  camera.lookAt(controls.target)
  const seg = INTRO.filter((s) => t >= s.t).pop()
  if (seg && introState.caption !== seg.l) { introState.caption = seg.l; caption(seg.k, seg.l) }
  const fire = (key, at, fn) => { if (t >= at && !introState.fired.has(key)) { introState.fired.add(key); fn() } }
  fire('doors', 29, () => playBuilding('portas_automaticas'))
  fire('elevator', 34.5, () => playBuilding('elevador'))
  fire('visitor', 26.5, async () => {
    if (!visitor || visitor.busy) return
    visitor.busy = true
    await walkTo(visitor, new THREE.Vector3(0.8, 0, 12.5), Math.PI, 1.35)
    await walkTo(visitor, new THREE.Vector3(0.8, 0, 8.6), Math.PI, 1.2)
    playClip(visitor, 'Idle_Talking_Loop')
    visitor.busy = false
  })
  if (t >= INTRO_DUR) endIntro(false)
}
async function tourDepartments() {
  const token = ++sequenceToken
  endIntro(true); flight = null
  sepTarget = 0.42
  await flyTo(new THREE.Vector3(40, 26, 52), new THREE.Vector3(0, 14, 0), 3)
  for (let n = 1; n <= 6; n++) {
    if (token !== sequenceToken) return
    goFloor(n)
    await wait(4.4)
  }
  if (token !== sequenceToken) return
  sepTarget = 0
  caption('', '')
  await flyTo(VIEWS.sede[0], VIEWS.sede[1], 3)
}
let meetingOn = false
async function moveToSeat(person, seat, rotY, via) {
  if (person.seated !== false) {
    playClip(person, 'Sitting_Exit', { once: true })
    await wait(clipDur(person, 'Sitting_Exit') * 0.92)
  }
  for (const wp of via) await walkTo(person, wp, rotY)
  await walkTo(person, seat, rotY)
  playClip(person, 'Sitting_Enter', { once: true })
  await wait(clipDur(person, 'Sitting_Enter') * 0.92)
  playClip(person, 'Sitting_Talking_Loop')
  person.seated = true
}
async function toggleMeeting() {
  const execs = ['supervisor', 'challenger', 'strategist', 'magnus']
    .map((n) => peopleByAgent.get(n)).filter(Boolean)
  if (execs.some((p) => p.busy)) return
  meetingOn = !meetingOn
  $('btn-meeting').classList.toggle('active', meetingOn)
  toast(meetingOn ? 'Conselho Executivo reunido no 5º andar.' : 'Reunião encerrada — retorno às mesas.')
  const seats = [new THREE.Vector3(-1.05, 0, 3.3), new THREE.Vector3(0, 0, 3.3),
    new THREE.Vector3(1.05, 0, 3.3), new THREE.Vector3(0, 0, 5.95)]
  await Promise.all(execs.map(async (p, i) => {
    p.busy = true
    try {
      if (meetingOn) {
        const seat = seats[i], rot = i === 3 ? Math.PI : 0
        const via = i === 3
          ? [new THREE.Vector3(p.home.x, 0, 0), new THREE.Vector3(3.6, 0, 1.2), new THREE.Vector3(3.6, 0, 5.95)]
          : [new THREE.Vector3(p.home.x, 0, 0), new THREE.Vector3(seat.x, 0, 1.6)]
        await moveToSeat(p, seat, rot, via)
        if (p.agent === 'MAGNUS') playClip(p, 'Sitting_Talking_Loop')
      } else {
        const viaBack = i === 3
          ? [new THREE.Vector3(3.6, 0, 5.95), new THREE.Vector3(3.6, 0, 1.2), new THREE.Vector3(p.home.x, 0, 0)]
          : [new THREE.Vector3(p.model.position.x, 0, 1.6), new THREE.Vector3(p.home.x, 0, 0)]
        await moveToSeat(p, p.home, p.homeRot, viaBack)
      }
    } finally { p.busy = false }
  }))
}

/* ------------------------------------------- som ambiente (sintetizado) */
const ambience = { ctx: null, gain: null, birdTimer: null }
function setVolume(v) {
  if (v > 0 && !ambience.ctx) {
    const ctx = new (window.AudioContext || window.webkitAudioContext)()
    const len = ctx.sampleRate * 3
    const buffer = ctx.createBuffer(1, len, ctx.sampleRate)
    const data = buffer.getChannelData(0)
    let last = 0
    for (let i = 0; i < len; i++) { const white = Math.random() * 2 - 1; last = (last + 0.02 * white) / 1.02; data[i] = last * 3.2 }
    const src = ctx.createBufferSource(); src.buffer = buffer; src.loop = true
    const filter = ctx.createBiquadFilter(); filter.type = 'lowpass'; filter.frequency.value = 520
    const gain = ctx.createGain(); gain.gain.value = 0
    const lfo = ctx.createOscillator(); lfo.frequency.value = 0.09
    const lfoGain = ctx.createGain(); lfoGain.gain.value = 190
    lfo.connect(lfoGain); lfoGain.connect(filter.frequency)
    src.connect(filter); filter.connect(gain); gain.connect(ctx.destination)
    src.start(); lfo.start()
    ambience.ctx = ctx; ambience.gain = gain
    ambience.birdTimer = setInterval(() => {
      if (!ambience.gain || ambience.gain.gain.value < 0.01 || nightFactor > 0.6) return
      const o = ctx.createOscillator(), g = ctx.createGain()
      const t0 = ctx.currentTime
      o.frequency.setValueAtTime(2400 + Math.random() * 900, t0)
      o.frequency.exponentialRampToValueAtTime(1700 + Math.random() * 600, t0 + 0.16)
      g.gain.setValueAtTime(0, t0)
      g.gain.linearRampToValueAtTime(0.035, t0 + 0.03)
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + 0.22)
      o.connect(g); g.connect(ctx.destination); o.start(t0); o.stop(t0 + 0.25)
    }, 4200)
  }
  if (ambience.ctx) {
    ambience.ctx.resume()
    ambience.gain.gain.linearRampToValueAtTime(v * 0.5, ambience.ctx.currentTime + 0.6)
  }
}

/* ------------------------------- telas e eventos reais do backend */
function setScreen(name, content) {
  const meshes = screens.get(name.startsWith('screen_') ? name : 'screen_' + name)
  if (!meshes) return false
  let tex
  if (content instanceof THREE.Texture) tex = content
  else if (content && content.isCanvasElement) { tex = new THREE.CanvasTexture(content); tex.colorSpace = THREE.SRGBColorSpace }
  else {
    const lines = Array.isArray(content) ? content : [String(content ?? '')]
    tex = screenCanvas(lines[0] || name.replace('screen_', '').toUpperCase(), lines[1] || '')
  }
  for (const m of meshes) m.material = new THREE.MeshBasicMaterial({ map: tex })
  return true
}
/* Mapa evento WebSocket -> animação (assets/animations/event-map.json).
   Só reage a eventos recebidos; nenhum resultado financeiro é inventado. */
async function handleEvent(evt) {
  if (!evt || typeof evt !== 'object') return
  const type = evt.type || evt.event
  const person = peopleByAgent.get(evt.agent_id) || peopleByAgent.get(String(evt.agent || '').toLowerCase())
  if (evt.screen && (evt.text || evt.lines)) setScreen(evt.screen, evt.lines || evt.text)
  switch (type) {
    case 'agent_started': if (person && !person.busy) playClip(person, 'Sitting_Idle_Loop'); break
    case 'agent_analyzing': if (person && !person.busy) playClip(person, 'Sitting_Talking_Loop'); break
    case 'agent_completed': case 'risk_approved': case 'simulation_order_closed':
      if (person && !person.busy) { playClip(person, 'Yes', { once: true });
        setTimeout(() => !person.busy && playClip(person, 'Sitting_Idle_Loop'), clipDur(person, 'Yes') * 1000) }
      break
    case 'agent_error': case 'risk_rejected':
      if (person && !person.busy) playClip(person, 'Idle_FoldArms_Loop'); break
    case 'decision_created': {
      const magnus = peopleByAgent.get('magnus')
      if (magnus && !magnus.busy) playClip(magnus, 'Sitting_Talking_Loop')
      break }
    case 'market_updated': case 'simulation_order_created':
      if (person && !person.busy) playClip(person, 'Interact', { once: true }); break
    case 'portfolio_updated':
      if (person && !person.busy) playClip(person, 'Idle_TalkingPhone_Loop'); break
    case 'meeting_started': if (!meetingOn) toggleMeeting(); break
    case 'meeting_completed': if (meetingOn) toggleMeeting(); break
    case 'system_halted':
      for (const p of people) if (!p.busy && p.agent) playClip(p, 'Idle_FoldArms_Loop')
      toast('Sistema em pausa (evento do backend).')
      break
  }
}
let wsConn = null
function connectWebSocket(url) {
  if (wsConn) wsConn.close()
  wsConn = new WebSocket(url)
  wsConn.onmessage = (msg) => { try { handleEvent(JSON.parse(msg.data)) } catch { /* ignora mensagens não-JSON */ } }
  wsConn.onopen = () => toast('Conectado ao backend — eventos ao vivo ativos.')
  wsConn.onclose = () => { wsConn = null }
  return wsConn
}

/* ------------------------------------------------------------- interface */
function toastReady() { toast('Sede carregada: 6 andares, 24 funcionários, frota e ilha.') }
function wireUI() {
  $('btn-intro').onclick = () => startIntro()
  $('skip').onclick = () => endIntro(true)
  $('btn-tour').onclick = () => tourDepartments()
  $('btn-meeting').onclick = () => { goFloor(5); toggleMeeting() }
  $('btn-elevator').onclick = () => {
    playBuilding('elevador')
    flyTo(new THREE.Vector3(24, 10, 24), new THREE.Vector3(13.6, 9, 0), 2.6)
    toast('Elevador panorâmico em operação.')
  }
  $('btn-rain').onclick = (e) => {
    rainOn = !rainOn; rain.visible = rainOn
    e.currentTarget.classList.toggle('active', rainOn)
    applyTimeOfDay()
    toast(rainOn ? 'Chuva tropical sobre a ilha.' : 'Céu limpo novamente.')
  }
  $('btn-names').onclick = (e) => {
    const on = e.currentTarget.classList.toggle('active')
    for (const p of people) p.label.visible = on
  }
  $('btn-photo').onclick = () => {
    renderer.render(scene, camera)
    canvas.toBlob((blob) => {
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = `palacio-quant-ai-${nightFactor > 0.5 ? 'noite' : 'dia'}.png`
      a.click(); URL.revokeObjectURL(a.href)
    })
  }
  document.querySelectorAll('#side [data-floor]').forEach((b) =>
    b.onclick = () => goFloor(+b.dataset.floor))
  document.querySelectorAll('#side [data-view]').forEach((b) =>
    b.onclick = () => {
      sequenceToken++; sepTarget = b.dataset.view === 'cobertura' ? 0 : sepTarget
      const v = VIEWS[b.dataset.view]
      flyTo(v[0], v[1], 3)
      document.querySelectorAll('#side [data-floor]').forEach((x) => x.classList.remove('active'))
    })
  $('separate').addEventListener('input', (e) => { sepTarget = e.target.value / 100; applySeparation(sepTarget) })
  $('quality').value = qualityName
  $('quality').onchange = (e) => {
    qualityName = e.target.value
    applyQuality(qualityName === 'auto' ? (innerWidth < 760 ? 'media' : 'alta') : qualityName)
    toast(`Qualidade: ${e.target.selectedOptions[0].textContent}`)
  }
  $('timemode').onchange = (e) => {
    const v = e.target.value
    if (v === 'auto') timeMode = 'auto'
    else { timeMode = 'fixo'; fixedHour = v === 'dia' ? 10.5 : v === 'por-do-sol' ? 18.1 : 21.6 }
    applyTimeOfDay()
  }
  $('volume').addEventListener('input', (e) => setVolume(e.target.value / 100))
  canvas.addEventListener('pointerdown', () => {
    sequenceToken++
    if (flight) { flight.resolve?.(); flight = null }
    caption('', '')
  })
  $('bench-close').onclick = () => $('bench').classList.remove('on')
}

/* ------------------------------------------------------ loop principal */
const clock = new THREE.Clock()
let elapsed = 0, fpsFrames = 0, fpsTime = 0, fpsAvg = 60, idleTimer = 6, strollTimer = 16, adaptTimer = 0
const bench = { active: false, frames: [], until: 0 }
let manualMode = false
function animate() {
  requestAnimationFrame(animate)
  if (manualMode) return
  const rawDt = clock.getDelta()
  tick(Math.min(rawDt, 0.05), rawDt)
}
function tick(dt, rawDt, render = true) {
  elapsed += dt
  windUniform.value = elapsed
  oceanUniforms.uTime.value = elapsed
  if (window.__poolTex) { window.__poolTex.offset.set(elapsed * 0.014, elapsed * 0.009) }
  waterfallUniforms.uTime.value = elapsed
  if (buildingMixer) buildingMixer.update(dt)
  const camDist = camera.position.length()
  for (const p of people) {
    if (effectiveQuality === 'baixa' && camDist > 190 && p.agent !== 'MAGNUS') continue
    p.mixer.update(dt)
    // respiração sutil quando parado
    if (!p.busy) p.model.position.y = p.home.y + Math.sin(elapsed * 1.5 + p.phase) * 0.006
  }
  updateVehicles(dt, elapsed, nightFactor)
  updateIntro(Math.min(rawDt, 0.5))
  if (flight) {
    flight.t += Math.min(rawDt, 0.5)
    const k = smooth(clamp(flight.t / flight.dur, 0, 1))
    camera.position.lerpVectors(flight.fromP, flight.toP, k)
    controls.target.lerpVectors(flight.fromT, flight.toT, k)
    if (flight.t >= flight.dur) { flight.resolve?.(); flight = null }
  }
  if (Math.abs(sepTarget - separation) > 0.0005)
    applySeparation(separation + Math.sign(sepTarget - separation) * Math.min(Math.abs(sepTarget - separation), Math.min(rawDt, 0.5) / 2.6))
  // vida da ilha
  sculpture.rotation.y += dt * 0.35
  sculpture.children[1].rotation.z += dt * 0.5
  fountainJets.position.y = Math.sin(elapsed * 6) * 0.03
  yacht.position.y = -0.15 + Math.sin(elapsed * 0.7) * 0.14
  yacht.rotation.z = Math.sin(elapsed * 0.55) * 0.012
  const radar = yacht.getObjectByName('radar'); if (radar) radar.rotation.y += dt * 1.4
  barrierArm.rotation.z = (Math.sin(elapsed * 0.22) > 0.55) ? -1.15 : 0
  for (const c of clouds.children) {
    c.position.x += dt * c.userData.speed
    if (c.position.x > 820) c.position.x = -820
  }
  for (const b of birds) {
    const u = b.userData
    u.a += dt * u.speed
    b.position.set(Math.cos(u.a) * u.r, u.h + Math.sin(elapsed * 0.8 + u.ph) * 2.2, Math.sin(u.a) * u.r)
    b.rotation.y = -u.a + (u.speed > 0 ? 0 : Math.PI)
    const flap = Math.sin(elapsed * u.flap + u.ph) * 0.75
    u.wl.rotation.z = flap; u.wr.rotation.z = -flap
  }
  if (rainOn) {
    const pos = rain.geometry.attributes.position
    for (let i = 0; i < pos.count; i++) {
      let y = pos.getY(i) - dt * 34
      if (y < 0) y = 66
      pos.setY(i, y)
    }
    pos.needsUpdate = true
  }
  // helicóptero: ciclo de voo a cada ~90 s
  {
    const cycle = elapsed % 92, home = heli.userData.home
    let rotorSpeed = 1.6
    if (cycle > 56 && cycle < 86) {
      const k = (cycle - 56) / 30
      const lift = smooth(clamp(k / 0.16, 0, 1)) * smooth(clamp((1 - k) / 0.16, 0, 1))
      const a = 0.7 + k * Math.PI * 2
      const circle = new THREE.Vector3(Math.cos(a) * 74, 44, Math.sin(a) * 74)
      heli.position.lerpVectors(home, circle, lift)
      heli.position.y = lerp(home.y, 44, lift) + Math.sin(elapsed * 2.2) * 0.25 * lift
      heli.rotation.y = -a + Math.PI / 2 + (1 - lift) * 0.7
      rotorSpeed = 26
    } else {
      heli.position.copy(home); heli.rotation.y = 0.7
      rotorSpeed = cycle > 52 ? 14 : 1.6
    }
    heliRotor.rotation.y += dt * rotorSpeed
    heliTail.rotation.z += dt * rotorSpeed * 2.4
  }
  // comportamentos ambientes (sem inventar operações)
  idleTimer -= dt; strollTimer -= dt
  if (idleTimer < 0) {
    idleTimer = 7 + rand() * 6
    const seated = people.filter((p) => p.agent && !p.busy && p.seated !== false)
    const p = seated[Math.floor(rand() * seated.length)]
    if (p) playClip(p, rand() > 0.45 ? 'Sitting_Talking_Loop' : 'Sitting_Idle_Loop')
  }
  if (strollTimer < 0) {
    strollTimer = 15 + rand() * 14
    if (!introState && !meetingOn) {
      const candidates = people.filter((p) => p.agent && p.agent !== 'MAGNUS' && p.agent !== 'RECEPCIONISTA' && !p.busy)
      const p = candidates[Math.floor(rand() * candidates.length)]
      if (p) stroll(p)
    }
  }
  // FPS + qualidade adaptativa
  fpsFrames++; fpsTime += rawDt
  if (bench.active && rawDt < 30) { bench.frames.push(rawDt * 1000); bench.real += rawDt }
  if (fpsTime >= 0.5) {
    fpsAvg = fpsFrames / fpsTime
    $('fps').textContent = `${Math.round(fpsAvg)} FPS`
    fpsFrames = 0; fpsTime = 0
    if (qualityName === 'auto') {
      adaptTimer += 0.5
      if (adaptTimer > 4) {
        adaptTimer = 0
        const order = ['baixa', 'media', 'alta', 'ultra']
        const idx = order.indexOf(effectiveQuality)
        if (fpsAvg < 42 && idx > 0) applyQuality(order[idx - 1])
        else if (fpsAvg > 57 && idx < 2) applyQuality(order[idx + 1])
      }
    }
  }
  if (bench.active && bench.real > bench.seconds && bench.frames.length >= 4) finishBenchmark()
  if (controls.enabled) controls.update()
  if (render) { if (postEnabled) composer.render(); else renderer.render(scene, camera) }
}
function resize() {
  renderer.setSize(innerWidth, innerHeight, false)
  composer.setPixelRatio(renderer.getPixelRatio())
  composer.setSize(innerWidth, innerHeight)
  camera.aspect = innerWidth / innerHeight
  camera.updateProjectionMatrix()
}
addEventListener('resize', resize)

/* ------------------------------------------- HDRI e texturas reais CC0
   Poly Haven (CC0), carregados progressivamente do CDN; se algo falhar,
   as texturas procedurais e o RoomEnvironment continuam valendo. */
const PH = 'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k'
function loadRealAssets() {
  new RGBELoader().load(
    'https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/syferfontein_18d_clear_puresky_1k.hdr',
    (tex) => {
      const env = pmrem.fromEquirectangular(tex).texture
      scene.environment = env
      tex.dispose()
      window.__hdriLoaded = true
    }, undefined, () => {})
  const loader = new THREE.TextureLoader()
  loader.setCrossOrigin('anonymous')
  const sets = {
    'real-marble': [`${PH}/marble_01/marble_01_diff_1k.jpg`, `${PH}/marble_01/marble_01_nor_gl_1k.jpg`, 3, 3],
    'real-asphalt': [`${PH}/asphalt_02/asphalt_02_diff_1k.jpg`, `${PH}/asphalt_02/asphalt_02_nor_gl_1k.jpg`, 1, 1],
    'real-wood': [`${PH}/oak_wood_planks/oak_wood_planks_diff_1k.jpg`, `${PH}/oak_wood_planks/oak_wood_planks_nor_gl_1k.jpg`, 3, 3],
    'real-bark': [`${PH}/bark_brown_01/bark_brown_01_diff_1k.jpg`, null, 2, 3],
  }
  const targets = {}
  scene.traverse((o) => {
    const m = o.material
    if (m && sets[m.name]) (targets[m.name] ||= []).push(m)
    if (m && m.name === 'real-terrain') (targets['real-terrain'] ||= []).push(m)
  })
  const prep = (tex, rx, ry, srgb) => {
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping
    tex.repeat.set(rx, ry); tex.anisotropy = 8
    if (srgb) tex.colorSpace = THREE.SRGBColorSpace
    return tex
  }
  for (const [name, [diff, nor, rx, ry]] of Object.entries(sets)) {
    if (!targets[name]) continue
    loader.load(diff, (tex) => {
      for (const m of targets[name]) {
        m.map = prep(tex.clone(), rx, ry, true)
        m.bumpMap = null
        if (m.color) m.color.set(name === 'real-bark' ? 0xc9b096 : 0xffffff)
        m.needsUpdate = true
      }
      window.__realTextures = (window.__realTextures || 0) + 1
    }, undefined, () => {})
    if (nor) loader.load(nor, (tex) => {
      for (const m of targets[name]) {
        m.normalMap = prep(tex.clone(), rx, ry, false)
        m.normalScale = new THREE.Vector2(0.75, 0.75)
        m.needsUpdate = true
      }
    }, undefined, () => {})
  }
  if (targets['real-terrain']) {
    loader.load(`${PH}/leafy_grass/leafy_grass_diff_1k.jpg`, (tex) => {
      for (const m of targets['real-terrain']) {
        m.bumpMap = prep(tex, 90, 90, false)
        m.bumpScale = 0.5
        m.needsUpdate = true
      }
      window.__realTextures = (window.__realTextures || 0) + 1
    }, undefined, () => {})
  }
}

/* ------------------------------------------------------------ benchmark */
function runBenchmark(seconds = 12) {
  bench.active = true; bench.frames = []; bench.real = 0; bench.seconds = seconds; clock.getDelta()
  $('bench').classList.add('on')
  $('bench-json').textContent = `Medindo por ${seconds} s — circule pela ilha…`
}
function finishBenchmark() {
  bench.active = false
  const frames = bench.frames.slice(2).sort((a, b) => a - b)
  const avg = frames.reduce((s, v) => s + v, 0) / Math.max(frames.length, 1)
  const result = {
    ambiente: 'PALÁCIO QUANT AI — Secret Island V5.0',
    qualidade: effectiveQuality,
    resolucao: `${canvas.width}x${canvas.height}`,
    pixelRatio: renderer.getPixelRatio(),
    fpsMedio: Math.round(1000 / avg * 10) / 10,
    frameMedioMs: Math.round(avg * 100) / 100,
    frameP95Ms: Math.round(frames[Math.floor(frames.length * 0.95)] * 100) / 100,
    drawCalls: renderer.info.render.calls,
    triangulos: renderer.info.render.triangles,
    funcionarios: people.filter((p) => p.agent).length,
    veiculos: vehicles.length,
    meta: '60 FPS no computador · 30 FPS no celular',
  }
  $('bench-json').textContent = JSON.stringify(result, null, 2)
  window.__palacioBenchmark = result
  return result
}

/* -------------------------------------------------------------- início */
async function init() {
  resize()
  animate()
  wireUI()
  applyTimeOfDay()
  setInterval(() => { if (timeMode === 'auto') applyTimeOfDay() }, 60000)
  try { await buildBuilding() } catch (e) { console.error(e); toast('Edifício não carregou — ilha disponível.') }
  roofNode = scene.getObjectByName('building-roof')
  roofExtras = scene.children.filter((o) => o.position && o.position.y >= 20.4)
  roofExtras.forEach((o) => { o.userData.baseY = o.position.y })
  try { await buildPeople() } catch (e) { console.error(e) }
  try {
    visitor = await addPerson({
      outfit: 'assets/characters/outfits/executivo-m.gltf',
      hair: 'assets/characters/hair/hair_simple-parted.gltf', skin: '#d19a6b',
      pos: new THREE.Vector3(3.2, 0, 27.5), rotY: Math.PI, clip: 'Idle_Loop',
      parent: scene, name: 'VISITANTE',
    })
    visitor.seated = false
  } catch (e) { console.error(e) }
  try { await buildVehicles() } catch (e) { console.error(e) }
  loadStatus('Ajustando luz, vento e maré…', 94)
  applyQuality(qualityName === 'auto' ? (innerWidth < 760 ? 'media' : 'alta') : qualityName)
  applySeparation(0)
  loadStatus('Bem-vindo à ilha.', 100)
  await wait(0.45)
  $('loader').classList.add('done')
  $('hud').classList.add('on')
  loadRealAssets()
  window.__palacioReady = true
  const captura = params.get('captura')
  if (captura) {
    const floorMatch = captura.match(/^andar-(\d)$/)
    if (captura === 'ilha-noite') { timeMode = 'fixo'; fixedHour = 21.6; applyTimeOfDay(); flyTo(VIEWS.ilha[0], VIEWS.ilha[1], 0.1) }
    else if (floorMatch) goFloor(+floorMatch[1])
    else if (VIEWS[captura]) flyTo(VIEWS[captura][0], VIEWS[captura][1], 0.1)
    else flyTo(VIEWS.ilha[0], VIEWS.ilha[1], 0.1)
  } else if (params.get('benchmark')) {
    flyTo(VIEWS.sede[0], VIEWS.sede[1], 0.1)
    runBenchmark(parseFloat(params.get('benchmark')) || 12)
  } else if (params.get('intro') !== '0') {
    startIntro()
  } else {
    flyTo(VIEWS.sede[0], VIEWS.sede[1], 0.1)
    toastReady()
  }
  if (params.get('ws')) connectWebSocket(params.get('ws'))
}
window.PalacioQuantAI = {
  handleEvent, connectWebSocket, setScreen, goFloor, startIntro, flyTo, views: VIEWS,
  setSeparation: (t) => { sepTarget = clamp(t, 0, 1) },
  skipIntro: () => endIntro(true), tourDepartments, toggleMeeting, runBenchmark,
  setQuality: (q) => { qualityName = q; applyQuality(q === 'auto' ? 'alta' : q) },
  setHour: (h) => { timeMode = 'fixo'; fixedHour = h; applyTimeOfDay() },
  setRain: (on) => { rainOn = !!on; rain.visible = rainOn; applyTimeOfDay() },
  stepFrame: (dt = 1 / 24, render = true) => { manualMode = true; tick(dt, dt, render) },
  resume: () => { manualMode = false; clock.getDelta() },
  people, vehicles, screens, scene, camera, renderer,
}
init()
