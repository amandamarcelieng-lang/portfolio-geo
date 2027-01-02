import * as THREE from './vendor/three.module.js';
import {OrbitControls} from './vendor/OrbitControls.js';

const D = window.DADOS;
const parametros = new URLSearchParams(location.search);
const EN = parametros.get('lang') === 'en';
const L = (pt, en) => EN ? en : pt;
if (parametros.has('embed')) document.documentElement.classList.add('embed');
if (EN) {
  document.documentElement.lang = 'en';
  document.title = 'João Mendes river in 3D — conceptual screening';
  for (const el of document.querySelectorAll('[data-en]')) el.textContent = el.dataset.en;
  for (const el of document.querySelectorAll('[data-en-label]')) el.setAttribute('aria-label', el.dataset.enLabel);
}
const $ = id => document.getElementById(id);
const num = (v, c = 1) => v.toLocaleString(L('pt-BR', 'en-US'), {minimumFractionDigits: c, maximumFractionDigits: c});
const slider = $('h');
let uniforme = null;

function atualizar() {
  const t = D.tabela[Math.round(slider.value * 10)];
  $('hv').textContent = num(t.h) + ' m';
  $('km2').textContent = num(t.km2, 2) + ' km²';
  $('pct').textContent = num(t.pct) + '%';
  $('vias').textContent = num(t.vias_km) + ' km';
  const p = D.pontos.find(o => o.codigo === '6').limiares[String(D.limiar_km2)];
  const dentro = p.hand_m <= t.h;
  $('ocor').textContent = L('Ponto de alagamento registrado (PMSB): ', 'Recorded flood point (city sanitation plan): ') +
    num(p.hand_m, 2) + L(' m acima do leito, ', ' m above the channel, ') +
    (dentro ? L('dentro', 'inside') : L('fora', 'outside')) + L(' da mancha nesta altura.', ' the highlighted area at this height.');
  if (uniforme) { uniforme.value = t.h; desenhar(); }
}
const s = D.sensibilidade;
$('sens').textContent = L(
  `O resultado depende de onde se considera que o leito começa. Aqui: células que drenam pelo menos ${num(D.limiar_km2)} km². A 2 m de altura, a área seria de ${num(s['1.0']['2.0'], 2)} km² com 1,0 km² e de ${num(s['0.1']['2.0'], 2)} km² com 0,1 km².`,
  `The result depends on where the channel is taken to start. Here: cells draining at least ${num(D.limiar_km2)} km². At 2 m, the area would be ${num(s['1.0']['2.0'], 2)} km² with 1.0 km² and ${num(s['0.1']['2.0'], 2)} km² with 0.1 km².`);
const t2 = D.teste, pct = v => num(v, 0) + '%';
$('teste').textContent = L(
  `Comparação com os registros: um ponto de alagamento (PMSB, 2015) e ${t2.n} ruas citadas pela imprensa (São Sebastião, Bertha Motta Vieira, Irene Lopes Sodré e 56, no Engenho do Mato). A 2 m, ${pct(t2.citadas)} da extensão dessas ruas cai na mancha, contra ${pct(t2.bacia)} das ruas da bacia e ${pct(t2.planicie)} das ruas da planície. ${t2.n} ruas sorteadas na planície chegam a esse valor em ${pct(t2.sorteios)} dos sorteios: a mancha não está validada.`,
  `Comparison with records: one flood point (city sanitation plan, 2015) and ${t2.n} streets reported by the press (São Sebastião, Bertha Motta Vieira, Irene Lopes Sodré and 56, in Engenho do Mato). At 2 m, ${pct(t2.citadas)} of the length of these streets is inside the highlighted area, against ${pct(t2.bacia)} for all streets in the basin and ${pct(t2.planicie)} for streets on the plain. ${t2.n} streets drawn at random from the plain reach that figure in ${pct(t2.sorteios)} of draws: the highlighted area is not validated.`);
slider.addEventListener('input', atualizar);
if (document.documentElement.classList.contains('embed')) slider.value = 2;   // mesma altura da capa na página do estudo
let desenhar = () => {};
atualizar();

try {

  const cena = $('cena');
  const renderer = new THREE.WebGLRenderer({antialias: true, alpha: true});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  cena.prepend(renderer.domElement);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, 1, 10, 60000);

  const carregar = async uri => {
    const t = await new THREE.TextureLoader().loadAsync(uri);
    t.colorSpace = THREE.NoColorSpace;
    return t;
  };
  const [textura, hand] = await Promise.all([carregar(D.textura), carregar(D.hand)]);
  hand.magFilter = hand.minFilter = THREE.NearestFilter;
  hand.generateMipmaps = false;
  textura.anisotropy = renderer.capabilities.getMaxAnisotropy();

  const bin = Uint8Array.from(atob(D.cota), c => c.charCodeAt(0));
  const cota = new Uint16Array(bin.buffer);
  const W = D.nx * D.px, H = D.ny * D.px, BASE = -40;

  // malha do relevo: x = leste, -z = norte, y = cota em metros (o exagero é a escala do grupo)
  const indice = new Int32Array(D.mnx * D.mny).fill(-1);
  const pos = [], uv = [], tri = [];
  for (let r = 0; r < D.mny; r++) for (let c = 0; c < D.mnx; c++) {
    const v = cota[r * D.mnx + c];
    if (v === 65535) continue;
    const x = (c * D.mpx + D.px / 2), y = (r * D.mpx + D.px / 2);
    indice[r * D.mnx + c] = pos.length / 3;
    pos.push(x - W / 2, v / 10, y - H / 2);
    uv.push(x / W, 1 - y / H);
  }
  const bordas = new Map();
  const aresta = (a, b) => {
    const k = a < b ? a + '_' + b : b + '_' + a;
    if (bordas.has(k)) bordas.delete(k); else bordas.set(k, [a, b]);
  };
  const face = (a, b, c) => { tri.push(a, b, c); aresta(a, b); aresta(b, c); aresta(c, a); };
  for (let r = 0; r < D.mny - 1; r++) for (let c = 0; c < D.mnx - 1; c++) {
    const a = indice[r * D.mnx + c], b = indice[r * D.mnx + c + 1];
    const d = indice[(r + 1) * D.mnx + c], e = indice[(r + 1) * D.mnx + c + 1];
    const v = [a, d, e, b].filter(i => i >= 0);
    if (v.length === 4) { face(a, d, b); face(b, d, e); }
    else if (v.length === 3) face(v[0], v[1], v[2]);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  geo.setIndex(tri);

  uniforme = {value: Number(slider.value)};
  // ruas citadas: desenhadas numa camada própria, por cima da mancha
  const tela = document.createElement('canvas');
  tela.width = D.nx; tela.height = D.ny;
  const g2 = tela.getContext('2d');
  g2.strokeStyle = '#ff9f0a'; g2.lineWidth = 5; g2.lineCap = g2.lineJoin = 'round';
  for (const rua of D.ruas) for (const linha of rua.linhas) {
    g2.beginPath();
    linha.forEach(([c, r], i) => g2[i ? 'lineTo' : 'moveTo'](c + .5, r + .5));
    g2.stroke();
  }
  const citadas = new THREE.CanvasTexture(tela);
  citadas.colorSpace = THREE.NoColorSpace;
  const relevo = new THREE.Mesh(geo, new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    uniforms: {textura: {value: textura}, mapaHand: {value: hand}, citadas: {value: citadas}, altura: uniforme},
    vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: `
      uniform sampler2D textura, mapaHand, citadas; uniform float altura; varying vec2 v;
      void main(){
        vec3 cor = texture2D(textura, v).rgb;
        float dm = floor(texture2D(mapaHand, v).r * 255.0 + 0.5);
        if (altura > 0.0 && dm < 254.5 && dm <= altura * 10.0 + 0.01) {
          float fundo = clamp((altura - dm / 10.0) / 3.0, 0.0, 1.0);
          cor = mix(cor, mix(vec3(0.36,0.78,1.0), vec3(0.02,0.30,0.85), fundo), 0.82);
        }
        vec4 rua = texture2D(citadas, v);
        cor = mix(cor, rua.rgb, rua.a);
        gl_FragColor = vec4(cor, 1.0);
      }`
  }));

  // paredes laterais, para o efeito de bloco
  const par = [];
  for (const [a, b] of bordas.values()) {
    const [ax, ay, az] = pos.slice(3 * a, 3 * a + 3), [bx, by, bz] = pos.slice(3 * b, 3 * b + 3);
    par.push(ax, ay, az, ax, BASE, az, bx, by, bz, bx, by, bz, ax, BASE, az, bx, BASE, bz);
  }
  const geoPar = new THREE.BufferGeometry();
  geoPar.setAttribute('position', new THREE.Float32BufferAttribute(par, 3));
  const paredes = new THREE.Mesh(geoPar, new THREE.MeshBasicMaterial({color: 0x3a3128, side: THREE.DoubleSide}));

  const grupo = new THREE.Group();
  grupo.add(relevo, paredes);
  grupo.scale.y = 2.5;
  scene.add(grupo);

  const controles = new OrbitControls(camera, renderer.domElement);
  controles.maxPolarAngle = Math.PI * 0.48;
  controles.addEventListener('change', () => desenhar());
  const rotulos = {'6': L('Alagamento (PMSB)', 'Flood point (2015 plan)'), S: L('Sensor de nível', 'Level sensor'), G: L('Galeria (2005)', 'Culvert (2005)')};
  const pinos = D.pontos.map(p => {
    const el = document.createElement('div');
    el.className = 'pino' + (p.codigo === '6' ? ' alaga' : '');
    el.innerHTML = '<span></span><i></i><b></b>';
    el.firstChild.textContent = rotulos[p.codigo];
    if (p.codigo === 'G') el.children[1].style.height = '42px';
    cena.append(el);
    const alt = cota[Math.round(p.lin / 2) * D.mnx + Math.round(p.col / 2)] / 10;
    return {el, alt, x: p.col * D.px + D.px / 2 - W / 2, z: p.lin * D.px + D.px / 2 - H / 2};
  });
  const v3 = new THREE.Vector3();
  desenhar = () => {
    renderer.render(scene, camera);
    for (const p of pinos) {
      v3.set(p.x, p.alt * grupo.scale.y, p.z).project(camera);
      const px = (v3.x + 1) / 2 * cena.clientWidth, py = (1 - v3.y) / 2 * cena.clientHeight;
      p.el.style.transform = `translate(${px}px, ${py}px) translate(-50%, calc(-100% + 5px))`;
      // perto da borda, só o rótulo desliza para dentro; o ponto continua no lugar
      const rotulo = p.el.firstChild, meia = rotulo.offsetWidth / 2 + 4;
      const desvio = Math.max(0, meia - px) - Math.max(0, px + meia - cena.clientWidth);
      rotulo.style.transform = `translateX(${desvio}px)`;
    }
  };

  let vista = 'persp';
  function enquadrar() {
    const meio = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    const dist = Math.max(H / 2 / meio, W / 2 / meio / camera.aspect);
    controles.target.set(0, 0, 0);
    if (vista === 'topo') camera.position.set(0, dist * 1.08, 1);
    else camera.position.set(0, dist * 0.68, dist * 0.82);
    controles.update();
    desenhar();
  }
  function ajustar() {
    renderer.setSize(cena.clientWidth, cena.clientHeight);
    camera.aspect = cena.clientWidth / cena.clientHeight;
    camera.updateProjectionMatrix();
    enquadrar();
  }
  for (const b of document.querySelectorAll('.seg button')) b.addEventListener('click', () => {
    b.parentElement.querySelectorAll('button').forEach(o => o.setAttribute('aria-pressed', o === b));
    if (b.dataset.vista) { vista = b.dataset.vista; enquadrar(); }
    else { grupo.scale.y = Number(b.dataset.exag); desenhar(); }
  });
  new ResizeObserver(ajustar).observe(cena);
  atualizar();
} catch (e) {
  console.error(e);
  $('erro').style.display = 'grid';
}
