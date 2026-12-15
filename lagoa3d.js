import * as THREE from './three.module.min.js';
/* Modelo 3D esquemático da Lagoa de Itaipu e da barra do mar.
   Terreno inventado para ilustrar o raciocínio. Não é mapa real, não tem escala. */
const box = document.getElementById('lagoa3d');
if (box) {
  const W = () => box.clientWidth, H = () => box.clientHeight;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, W() / H(), 0.1, 50);
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(W(), H());
  box.appendChild(renderer.domElement);

  scene.add(new THREE.HemisphereLight(0xffffff, 0xbcd0e0, 1.05));
  const sun = new THREE.DirectionalLight(0xffffff, 1.2); sun.position.set(-2, 3, 1.5); scene.add(sun);

  // --- terreno (x: oeste -> leste, z: norte -> sul), alturas em unidades do modelo
  const N = 140, S = 2;
  const rnd = (() => { let s = 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
  const bump = (x, z) => Math.sin(x * 7.1 + z * 3.3) * 0.5 + Math.sin(x * 3.7 - z * 6.1) * 0.5;
  const sm = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
  const lag = (x, z) => ((x + 0.18) / 0.42) ** 2 + ((z - 0.05) / 0.5) ** 2;           // <1 dentro da lagoa
  function height(x, z) {
    let h;
    // morros a oeste e ao norte
    const hills = sm(-0.35, -0.95, x) * (0.75 + 0.18 * bump(x * 1.3, z)) + sm(-0.45, -1.0, z) * 0.45 * (0.7 + 0.3 * bump(z, x));
    // planície ao redor da lagoa
    const plain = 0.035 + 0.06 * sm(0.0, 1.6, Math.sqrt(Math.max(0, lag(x, z))) - 1);
    h = plain + hills;
    // restinga (faixa de areia) entre a lagoa e o mar
    const strip = sm(0.2, 0.3, x) * (1 - sm(0.5, 0.62, x));
    h = h * (1 - strip) + (0.075 + 0.02 * bump(x * 2, z * 2)) * strip;
    // mar a leste
    const sea = sm(0.5, 0.75, x);
    h = h * (1 - sea) + (-0.04 - 0.35 * (x - 0.5)) * sea;
    // lagoa
    const inLag = 1 - sm(0.85, 1.0, lag(x, z));
    h = h * (1 - inLag) + (-0.09) * inLag;
    // canal (barra) cortando a restinga
    const cz = -0.28, cd = Math.abs(z - cz + 0.05 * Math.sin(x * 9));
    const canal = (1 - sm(0.035, 0.075, cd)) * sm(0.05, 0.25, x) * (1 - sm(0.55, 0.7, x));
    h = h * (1 - canal) + (-0.07) * canal;
    return h;
  }
  const geo = new THREE.PlaneGeometry(S, S, N, N); geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position, col = new Float32Array(pos.count * 3), c = new THREE.Color();
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), z = pos.getZ(i), h = height(x, z); pos.setY(i, h);
    if (h < -0.01) c.set(0xd9c9a0);                 // fundo
    else if (h < 0.1 && x > 0.2 && x < 0.62) c.set(0xf0dfae);   // areia
    else if (h < 0.16) c.set(0xa9d9b0);             // planície
    else if (h < 0.42) c.set(0x74bf8b);
    else c.set(0x4f9c70);                            // morros
    col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
  }
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3)); geo.computeVertexNormals();
  const terrain = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95 }));
  scene.add(terrain);
  // base do bloco
  const base = new THREE.Mesh(new THREE.BoxGeometry(S, 0.12, S), new THREE.MeshStandardMaterial({ color: 0xdfe6ec, roughness: 1 }));
  base.position.y = -0.46; scene.add(base);
  const skirt = new THREE.Mesh(new THREE.BoxGeometry(S + 0.002, 0.36, S + 0.002), new THREE.MeshStandardMaterial({ color: 0xcfd8df, roughness: 1 }));
  skirt.position.y = -0.22; scene.add(skirt);

  // água
  const water = new THREE.Mesh(new THREE.PlaneGeometry(S, S), new THREE.MeshStandardMaterial({ color: 0x2f9bff, transparent: true, opacity: 0.45, roughness: 0.15, metalness: 0.1 }));
  water.rotation.x = -Math.PI / 2; scene.add(water);

  // construções de exemplo na planície
  const houses = [], hg = new THREE.BoxGeometry(0.045, 0.04, 0.045);
  for (let k = 0; k < 400 && houses.length < 70; k++) {
    const x = -0.95 + rnd() * 1.15, z = -0.9 + rnd() * 1.8, h = height(x, z);
    if (h < 0.03 || h > 0.2 || lag(x, z) < 1.12) continue;
    if (houses.some(o => Math.hypot(o.position.x - x, o.position.z - z) < 0.06)) continue;
    const m = new THREE.Mesh(hg, new THREE.MeshStandardMaterial({ color: 0xc3ccd4, roughness: 0.8 }));
    m.position.set(x, h + 0.02, z); m.userData.h = h; scene.add(m); houses.push(m);
  }
  // etiquetas
  const tags = [['Mar', 0.88, 0.1, -0.05], ['Restinga', 0.4, 0.14, 0.25], ['Lagoa', -0.18, 0.0, 0.05], ['Barra (canal)', 0.42, 0.0, -0.4], ['Morros', -0.75, 0.75, -0.2]].map(([t, x, y, z]) => {
    const e = document.createElement('span'); e.className = 'l3-tag'; e.textContent = t; box.appendChild(e); return { e, v: new THREE.Vector3(x, y, z) };
  });

  // controle do nível do mar
  const MAXL = 0.2;
  const slider = document.getElementById('l3-level'), out = document.getElementById('l3-out'), st = document.getElementById('l3-state');
  function setLevel() {
    const f = +slider.value / 100, L = f * MAXL; water.position.y = L;
    out.textContent = '+' + (f * 2).toFixed(1).replace('.', ',') + ' m';
    houses.forEach(m => m.material.color.set(m.userData.h < L ? 0xff9f0a : 0xc3ccd4));
    const n = houses.filter(m => m.userData.h < L).length;
    st.textContent = f < 0.05 ? 'Nível atual: a restinga separa a lagoa do mar e a barra faz a troca de água.'
      : n === 0 ? 'O mar sobe, mas a planície ainda está seca. A barra recebe mais água salgada.'
      : f < 0.55 ? 'A água avança sobre a planície ao redor da lagoa. As construções em laranja ficam alagadas.'
      : 'O mar passa por cima da restinga e se junta à lagoa. Quase toda a planície fica alagada.';
  }
  slider.addEventListener('input', setLevel); setLevel();

  // câmera: arrastar gira, deslizar na vertical inclina
  let az = 0.9, el = 0.62, dist = 4.3, drag = null, auto = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  box.addEventListener('pointerdown', e => { drag = { x: e.clientX, y: e.clientY }; auto = false; box.setPointerCapture(e.pointerId); });
  box.addEventListener('pointermove', e => { if (!drag) return; az -= (e.clientX - drag.x) * 0.008; el = Math.min(1.25, Math.max(0.25, el + (e.clientY - drag.y) * 0.006)); drag = { x: e.clientX, y: e.clientY }; });
  const end = () => { drag = null; }; box.addEventListener('pointerup', end); box.addEventListener('pointercancel', end);
  function resize() { renderer.setSize(W(), H()); camera.aspect = W() / H(); camera.updateProjectionMatrix(); dist = W() < 420 ? 5.0 : 4.3; }
  new ResizeObserver(resize).observe(box); resize();

  let last = 0, visible = true;
  new IntersectionObserver(es => { visible = es[0].isIntersecting; }, { threshold: 0.05 }).observe(box);
  function frame(t) {
    requestAnimationFrame(frame); if (!visible) return;
    if (auto) az += (t - last) * 0.00012; last = t;
    camera.position.set(Math.sin(az) * Math.cos(el) * dist, Math.sin(el) * dist, Math.cos(az) * Math.cos(el) * dist);
    camera.lookAt(0, 0.08, 0);
    renderer.render(scene, camera);
    tags.forEach(({ e, v }) => { const p = v.clone().project(camera); e.style.transform = `translate(-50%,-50%) translate(${(p.x * 0.5 + 0.5) * W()}px,${(-p.y * 0.5 + 0.5) * H()}px)`; e.style.opacity = p.z < 1 ? 1 : 0; });
  }
  requestAnimationFrame(frame);
  window.__lagoa3dReady = true;
}
