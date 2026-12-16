/* Vista 3D da rede PV-01 a PV-05: relevo (SRTM 30 m), ruas, tubo enterrado e poços de visita. three.js local (vendor/). */
import * as THREE from 'three';
import { OrbitControls } from './vendor/OrbitControls.js';

export async function iniciar3D(host, slider, btnReset) {
  var dados = await (await fetch('estudos/rede-esgoto-pv01-pv05/rede-3d.json')).json();
  var nx = dados.nx, ny = dados.ny, passo = dados.passo, zmin = Infinity, zmax = -Infinity;
  dados.z.forEach(function (l) { l.forEach(function (v) { zmin = Math.min(zmin, v); zmax = Math.max(zmax, v); }); });
  var W = (nx - 1) * passo, D = (ny - 1) * passo, cx = W / 2, cz = -D / 2;
  var ex = +slider.value;

  var renderer;
  try { renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false }); } catch (e) { host.innerHTML = '<p class="rd3d-off">Seu navegador não conseguiu abrir a vista 3D. A prancha e o desenho CAD continuam disponíveis nas outras abas.</p>'; return; }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(0xf3f7fb); host.appendChild(renderer.domElement);
  var scene = new THREE.Scene(); scene.fog = new THREE.Fog(0xf3f7fb, W * 1.2, W * 3);
  var camera = new THREE.PerspectiveCamera(38, 1, 1, 5000);
  scene.add(new THREE.AmbientLight(0xffffff, 1.55)); var sol = new THREE.DirectionalLight(0xffffff, 1.5); sol.position.set(-W * .4, 400, D * .3); scene.add(sol);
  var controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true; controls.dampingFactor = .08; controls.maxPolarAngle = Math.PI * .49; controls.autoRotate = true; controls.autoRotateSpeed = .6;
  controls.addEventListener('start', function () { controls.autoRotate = false; });
  var grupo = new THREE.Group(); scene.add(grupo);

  function P(x, y, z) { return new THREE.Vector3(x, (z - zmin) * ex, -y); }   // x leste, y norte -> -z, z cota
  function cor(z) { var t = (z - zmin) / Math.max(1, zmax - zmin), a = new THREE.Color(0xd9efe3), b = new THREE.Color(0xf0e3c4), c = new THREE.Color(0xe6caa0); return t < .5 ? a.lerp(b, t * 2) : b.lerp(c, (t - .5) * 2); }

  function montar() {
    while (grupo.children.length) { var o = grupo.children.pop(); if (o.geometry) o.geometry.dispose(); }
    // terreno translúcido, para o tubo aparecer por baixo
    var pos = [], col = [], idx = [];
    for (var j = 0; j < ny; j++) for (var i = 0; i < nx; i++) { var z = dados.z[j][i], p = P(i * passo, j * passo, z); pos.push(p.x, p.y, p.z); var c = cor(z); col.push(c.r, c.g, c.b); }
    for (j = 0; j < ny - 1; j++) for (i = 0; i < nx - 1; i++) { var a = j * nx + i; idx.push(a, a + nx, a + 1, a + 1, a + nx, a + nx + 1); }
    var g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals();
    grupo.add(new THREE.Mesh(g, new THREE.MeshLambertMaterial({ vertexColors: true, transparent: true, opacity: .62, depthWrite: false, side: THREE.DoubleSide })));
    grupo.add(new THREE.LineSegments(new THREE.WireframeGeometry(g), new THREE.LineBasicMaterial({ color: 0x9fb4c8, transparent: true, opacity: .22 })));
    // ruas coladas no terreno
    dados.vias.forEach(function (l) { grupo.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(l.map(function (q) { return P(q[0], q[1], q[2] + .4); })), new THREE.LineBasicMaterial({ color: 0x7d8a99 }))); });
    dados.rios.forEach(function (l) { grupo.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(l.map(function (q) { return P(q[0], q[1], q[2] + .4); })), new THREE.LineBasicMaterial({ color: 0x2b7de9 }))); });
    // nomes das ruas (sprites com contorno branco, para ler sobre o relevo)
    (dados.nomes || []).forEach(function (q) {
      var cv = document.createElement('canvas'); cv.width = 512; cv.height = 64; var c2 = cv.getContext('2d'); c2.font = '700 34px sans-serif'; var wtxt = c2.measureText(q[0]).width; if (wtxt > 480) c2.font = '700 ' + Math.floor(34 * 480 / wtxt) + 'px sans-serif'; c2.textAlign = 'center'; c2.textBaseline = 'middle';
      c2.lineWidth = 7; c2.strokeStyle = 'rgba(255,255,255,.95)'; c2.strokeText(q[0], 256, 32); c2.fillStyle = '#1f2d3a'; c2.fillText(q[0], 256, 32);
      var sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(cv), depthTest: false, transparent: true })); sp.scale.set(84, 10.5, 1);
      var p = P(q[1], q[2], q[3]); sp.position.set(p.x, p.y + 3, p.z); sp.renderOrder = 9; grupo.add(sp);
    });
    // tubo enterrado (raio exagerado para dar para ver)
    var curva = new THREE.CatmullRomCurve3(dados.rede.map(function (q) { return P(q[0], q[1], q[3]); }), false, 'centripetal');
    grupo.add(new THREE.Mesh(new THREE.TubeGeometry(curva, 120, 1.3, 10, false), new THREE.MeshLambertMaterial({ color: 0x0f9a6b })));
    // poços de visita: do terreno até o fundo
    dados.pvs.forEach(function (q, k) {
      var topo = P(q[0], q[1], q[2]), fundo = P(q[0], q[1], q[3]), h = topo.y - fundo.y;
      var cil = new THREE.Mesh(new THREE.CylinderGeometry(2.2, 2.2, h, 20), new THREE.MeshLambertMaterial({ color: 0xe0245e, transparent: true, opacity: .85 })); cil.position.set(topo.x, (topo.y + fundo.y) / 2, topo.z); grupo.add(cil);
      var cv = document.createElement('canvas'); cv.width = 256; cv.height = 96; var cx2 = cv.getContext('2d'); cx2.fillStyle = 'rgba(255,255,255,.92)'; cx2.beginPath(); cx2.roundRect(4, 4, 248, 88, 18); cx2.fill(); cx2.strokeStyle = '#e0245e'; cx2.lineWidth = 3; cx2.stroke();
      cx2.fillStyle = '#14202b'; cx2.font = '700 30px sans-serif'; cx2.textAlign = 'center'; cx2.fillText('PV-0' + (k + 1), 128, 42); cx2.font = '500 22px sans-serif'; cx2.fillText('prof. ' + (q[2] - q[3]).toFixed(2).replace('.', ',') + ' m', 128, 74);
      var sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(cv), depthTest: false })); sp.scale.set(40, 15, 1); sp.position.set(topo.x, topo.y + 16, topo.z); sp.renderOrder = 10; grupo.add(sp);
    });
  }
  montar();

  function enquadrar() {
    var r = Math.max(W, D) * .72; camera.position.set(cx - r * .55, (zmax - zmin) * ex + r * .55, cz + r * .85); controls.target.set(cx, (zmax - zmin) * ex * .25, cz); controls.update();
  }
  enquadrar();
  slider.addEventListener('input', function () { ex = +slider.value; montar(); });
  btnReset.addEventListener('click', function () { slider.value = 2; ex = 2; montar(); controls.autoRotate = true; enquadrar(); });

  function tamanho() { var w = host.clientWidth || 600, h = host.clientHeight || 420; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
  new ResizeObserver(tamanho).observe(host); tamanho();
  var vivo = true;
  new IntersectionObserver(function (e) { vivo = e[0].isIntersecting; }).observe(host);
  (function laco() { requestAnimationFrame(laco); if (!vivo) return; controls.update(); renderer.render(scene, camera); })();
}
