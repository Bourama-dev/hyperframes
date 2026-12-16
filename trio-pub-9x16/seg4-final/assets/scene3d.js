/* Couche 3D three.js du final de la vidéo trio (Axya Group, Hakily, CléAvenir), 12,5 s.
 * Fonctions reprises de axya-pub-9x16/assets/scene3d.js.
 * Deux canevas WebGL : #c3b (derrière les éléments HTML) et #c3f (devant).
 * Les objets « coupés » (rubans, anneaux, logo X) sont dessinés moitié derrière / moitié devant
 * grâce à un plan de coupe z = 0 : ils s'enroulent vraiment autour d'Axi et des cartes.
 * Tout est calculé à partir du temps de la timeline GSAP : rendu identique à chaque image.
 * Repère : 1 unité = 1 px dans le plan z = 0 ; P(x, y, z) convertit des coordonnées écran.
 */
(function () {
  const T = window.THREE;
  const W = 1080, H = 1920, D = 2000;
  const tl = window.__timelines.main;

  /* ---------- utilitaires ---------- */
  const cl = x => Math.max(0, Math.min(1, x));
  const rp = (t, a, b) => cl((t - a) / (b - a));
  const eo3 = x => 1 - Math.pow(1 - x, 3);
  const ei3 = x => x * x * x;
  const eio = x => (x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
  const sio = x => -(Math.cos(Math.PI * x) - 1) / 2;
  const back = (x, s = 1.70158) => { if (x <= 0) return 0; const c = s + 1; return 1 + c * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };
  const lerp = (a, b, x) => a + (b - a) * x;
  const P = (x, y, z = 0) => new T.Vector3(x - W / 2, H / 2 - y, z);
  function rng(seed) { return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  const R = rng(6062);
  const C = h => new T.Color(h);
  const S = v => Math.max(1e-3, v);

  /* ---------- charte Axya (CSS de axyagroup.fr) ---------- */
  const BLUE = "#3b5bfd", BLUE2 = "#5b7bff", SKY = "#9fb2ff", CYAN = "#22d9c6", CYAN2 = "#2fe0e6", PURPLE = "#a45bff", VIOLET = "#7b3ff2", MAGENTA = "#ef2f77", ORANGE = "#ff8a3d", SKY2 = "#35c6f4";

  /* ---------- rendus, scène, caméra ---------- */
  function mkRenderer(id) {
    const r = new T.WebGLRenderer({ canvas: document.getElementById(id), antialias: true, alpha: true, preserveDrawingBuffer: true });
    r.setPixelRatio(1); r.setSize(W, H, false); r.setClearColor(0x000000, 0);
    r.toneMapping = T.NeutralToneMapping; r.localClippingEnabled = true;
    return r;
  }
  const rb = mkRenderer("c3b"), rf = mkRenderer("c3f");
  const scene = new T.Scene();
  const env = new T.PMREMGenerator(rb).fromScene(new window.RoomEnvironment(), 0.04).texture;
  const envF = new T.PMREMGenerator(rf).fromScene(new window.RoomEnvironment(), 0.04).texture;
  scene.environment = env;
  const cam = new T.PerspectiveCamera(2 * Math.atan(H / 2 / D) * 180 / Math.PI, W / H, 10, 9000);
  cam.position.set(0, 0, D);
  const key = new T.DirectionalLight(0xffffff, 1.5); key.position.set(-600, 900, 1500); scene.add(key);
  const rimC = new T.DirectionalLight(C(CYAN), 1.4); rimC.position.set(900, -400, -500); scene.add(rimC);
  const rimP = new T.DirectionalLight(C(PURPLE), 1.3); rimP.position.set(-900, -200, -400); scene.add(rimP);
  [key, rimC, rimP].forEach(l => l.layers.enableAll());

  const L_SPLIT = 1, L_BACK = 2, L_FRONT = 3;
  const clip = new T.Plane(new T.Vector3(0, 0, -1), 0);
  const setLayer = (o, l) => o.traverse(c => c.layers.set(l));
  const glossy = (color, o = {}) => new T.MeshPhysicalMaterial(Object.assign({ color, roughness: .24, metalness: .1, clearcoat: 1, clearcoatRoughness: .15 }, o));
  const split = m => { m.clippingPlanes = [clip]; return m; };

  /* ---------- le X du logo Axya en 3D (deux barres biseautées en dégradé) ---------- */
  function barGeo(len, wid, dep, c0, c1, c2) {
    const s = new T.Shape(), r = wid * .22, a = -len / 2, b = len / 2, h = wid / 2;
    // extrémités coupées en biais comme sur l'icône du site
    s.moveTo(a + r, -h); s.lineTo(b - wid * .35, -h); s.lineTo(b, h); s.lineTo(a + wid * .35, h); s.lineTo(a, -h + 1); s.lineTo(a + r, -h);
    const g = new T.ExtrudeGeometry(s, { depth: dep, bevelEnabled: true, bevelThickness: dep * .3, bevelSize: wid * .12, bevelSegments: 5, curveSegments: 6 });
    g.center(); g.computeVertexNormals();
    const pos = g.attributes.position, col = new Float32Array(pos.count * 3), c = new T.Color(), A = C(c0), B = C(c1), Z = C(c2);
    for (let i = 0; i < pos.count; i++) { const u = cl((pos.getX(i) + len / 2) / len); if (u < .5) c.copy(A).lerp(B, u * 2); else c.copy(B).lerp(Z, (u - .5) * 2); col.set([c.r, c.g, c.b], i * 3); }
    g.setAttribute("color", new T.BufferAttribute(col, 3));
    return g;
  }
  function makeX(k, layer) {
    const g = new T.Group(), L = 520 * k, Wd = 104 * k, Dp = 70 * k;
    const mat = () => { const m = glossy(0xffffff, { vertexColors: true, transparent: true, emissive: C("#1b2a9a"), emissiveIntensity: .35 }); if (layer === L_SPLIT) split(m); return m; };
    const pa = new T.Group(), pb = new T.Group();
    const a = new T.Mesh(barGeo(L, Wd, Dp, "#2a46ff", BLUE2, SKY), mat()); a.rotation.z = -.9; pa.add(a);
    const b = new T.Mesh(barGeo(L, Wd, Dp, BLUE, SKY, CYAN2), mat()); b.rotation.z = .9; b.position.z = 6 * k; pb.add(b);
    g.add(pa, pb); setLayer(g, layer);
    return { g, pa, pb, mats: [a.material, b.material] };
  }
  // assemblage : les deux barres arrivent de coins opposés et se verrouillent
  function assembleX(X, x, from) {
    const e = back(x, 1.3);
    X.pa.position.set(lerp(-from, 0, e), lerp(from * .8, 0, e), lerp(from * .7, 0, e)); X.pa.rotation.set(0, 0, lerp(-2.4, 0, eo3(x)));
    X.pb.position.set(lerp(from, 0, e), lerp(-from * .8, 0, e), lerp(from * .7, 0, e)); X.pb.rotation.set(0, 0, lerp(2.4, 0, eo3(x)));
    X.mats.forEach(m => { m.opacity = cl(x * 4); m.depthWrite = m.opacity > .98; });
  }

  /* ---------- ruban plat qui s'enroule (hélice) ---------- */
  function makeRibbon(o) {
    const N = o.n || 240, pos = new Float32Array((N + 1) * 2 * 3), col = new Float32Array((N + 1) * 2 * 3), idx = [];
    const f = u => { const a = u * Math.PI * 2 * o.turns + o.phase; const r = o.r * (o.bulge ? 0.82 + 0.3 * Math.sin(Math.PI * u) : 1); return new T.Vector3(r * Math.cos(a), lerp(o.y0, o.y1, u), r * Math.sin(a) * (o.flat || 1)); };
    const ca = C(o.c0), cb = C(o.c1), c = new T.Color();
    for (let i = 0; i <= N; i++) {
      const u = i / N, p = f(u), tg = f(Math.min(1, u + 1e-3)).sub(f(Math.max(0, u - 1e-3))).normalize();
      const radial = new T.Vector3(p.x, 0, p.z).normalize(); const bn = new T.Vector3().crossVectors(tg, radial).normalize();
      const w = o.w * (0.55 + 0.45 * Math.sin(Math.PI * u));
      const a = p.clone().addScaledVector(bn, w / 2), b = p.clone().addScaledVector(bn, -w / 2);
      pos.set([a.x, a.y, a.z, b.x, b.y, b.z], i * 6);
      c.copy(ca).lerp(cb, u); col.set([c.r, c.g, c.b, c.r, c.g, c.b], i * 6);
      if (i < N) { const j = i * 2; idx.push(j, j + 1, j + 2, j + 1, j + 3, j + 2); }
    }
    const geo = new T.BufferGeometry(); geo.setAttribute("position", new T.BufferAttribute(pos, 3)); geo.setAttribute("color", new T.BufferAttribute(col, 3));
    geo.setIndex(idx); geo.computeVertexNormals();
    const mesh = new T.Mesh(geo, split(glossy(0xffffff, { vertexColors: true, side: T.DoubleSide, transparent: true, roughness: .3, emissive: C("#141c66"), emissiveIntensity: .4 })));
    mesh.userData.N = N; return mesh;
  }
  const showRibbon = (m, tail, head) => { const N = m.userData.N; const s = Math.floor(tail * N), e = Math.ceil(head * N); m.geometry.setDrawRange(s * 6, Math.max(0, e - s) * 6); m.visible = e > s; };

  /* ---------- anneaux type gyroscope ---------- */
  function makeGyro(radii, colors, tube) {
    const g = new T.Group();
    const rings = radii.map((r, i) => { const m = new T.Mesh(new T.TorusGeometry(r, tube, 24, 220), split(glossy(colors[i], { transparent: true, emissive: C(colors[i]), emissiveIntensity: .25 }))); g.add(m); return m; });
    return { g, rings };
  }

  /* ---------- confettis 3D (instanciés) ---------- */
  function makeConfetti(n, colors, size) {
    const geo = new T.BoxGeometry(size, size * .5, 2);
    const mesh = new T.InstancedMesh(geo, new T.MeshStandardMaterial({ roughness: .4, metalness: .2, side: T.DoubleSide }), n);
    const parts = [];
    for (let i = 0; i < n; i++) {
      mesh.setColorAt(i, C(colors[i % colors.length]));
      const a = R() * Math.PI * 2, el = (R() - .5) * 1.2;
      parts.push({ dir: new T.Vector3(Math.cos(a) * Math.cos(el), Math.sin(a) * Math.cos(el), Math.sin(el)), dist: 380 + R() * 520, spin: new T.Vector3(R() * 14 - 7, R() * 14 - 7, R() * 14 - 7), s: .6 + R() * .8 });
    }
    mesh.instanceColor.needsUpdate = true;
    return { mesh, parts };
  }
  const dummy = new T.Object3D();
  function placeConfetti(cf, origin, tau, fade, grav) {
    cf.parts.forEach((p, i) => {
      const d = p.dist * eo3(cl(tau * 1.7));
      dummy.position.copy(origin).addScaledVector(p.dir, d); dummy.position.y -= grav * tau * tau;
      dummy.rotation.set(p.spin.x * tau, p.spin.y * tau, p.spin.z * tau);
      dummy.scale.setScalar(S(p.s * (1 - fade) * cl(tau * 8)));
      dummy.updateMatrix(); cf.mesh.setMatrixAt(i, dummy.matrix);
    });
    cf.mesh.instanceMatrix.needsUpdate = true;
  }

  /* ---------- poussière d'étoiles permanente (fond vivant) ---------- */
  const dotTex = (() => { const c = document.createElement("canvas"); c.width = c.height = 64; const x = c.getContext("2d"); const g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, "#fff"); g.addColorStop(.45, "#ffffff88"); g.addColorStop(1, "#fff0"); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new T.CanvasTexture(c); })();
  const NP = 380, ppos = new Float32Array(NP * 3), pcol = new Float32Array(NP * 3), pbase = [];
  for (let i = 0; i < NP; i++) { const b = { x: (R() - .5) * 1500, y: (R() - .5) * 2300, z: -1400 + R() * 1200, v: 20 + R() * 70, ph: R() * 6 }; pbase.push(b); const c = C([CYAN, SKY, PURPLE, "#ffffff"][i % 4]); pcol.set([c.r, c.g, c.b], i * 3); }
  const pgeo = new T.BufferGeometry(); pgeo.setAttribute("position", new T.BufferAttribute(ppos, 3)); pgeo.setAttribute("color", new T.BufferAttribute(pcol, 3));
  const dust = new T.Points(pgeo, new T.PointsMaterial({ size: 13, map: dotTex, vertexColors: true, transparent: true, depthWrite: false, blending: T.AdditiveBlending }));
  setLayer(dust, L_BACK); scene.add(dust);

  /* ======================= OBJETS ======================= */
  // F2 : deux rubans qui enlacent les 3 cartes de sites
  const ribF = new T.Group(); ribF.position.copy(P(540, 1040));
  const ribFa = makeRibbon({ r: 560, y0: -620, y1: 620, turns: 1.8, phase: .3, w: 24, c0: CYAN2, c1: PURPLE, bulge: true, n: 320, flat: .55 });
  const ribFb = makeRibbon({ r: 600, y0: 600, y1: -600, turns: 1.4, phase: 2.8, w: 18, c0: "#ffffff", c1: "#ec4899", bulge: true, n: 320, flat: .55 });
  ribF.add(ribFa, ribFb); setLayer(ribF, L_SPLIT); scene.add(ribF);
  // F3 : le X de fin, son anneau, et 3 sphères (une par marque) qui orbitent
  const XE = makeX(.55, L_SPLIT); XE.g.position.copy(P(540, 265)); scene.add(XE.g);
  const ringE = makeGyro([230, 270], [CYAN, PURPLE], 5); ringE.g.position.copy(P(540, 265)); setLayer(ringE.g, L_SPLIT); scene.add(ringE.g);
  const orbE = new T.Group(); orbE.position.copy(P(540, 265));
  const orbsE = [CYAN, "#3366ff", "#ec4899"].map(c => { const m = new T.Mesh(new T.SphereGeometry(26, 40, 28), split(glossy(c, { emissive: C(c), emissiveIntensity: .2 }))); orbE.add(m); return m; });
  setLayer(orbE, L_SPLIT); scene.add(orbE);
  const confE = makeConfetti(60, [CYAN, BLUE2, PURPLE, "#ffffff", "#3366ff", "#ec4899", "#14c8e6"], 22);
  setLayer(confE.mesh, L_FRONT); scene.add(confE.mesh);

  const cb = document.getElementById("c3b"), cf = document.getElementById("c3f");
  function update(t) {
    for (let i = 0; i < NP; i++) { const b = pbase[i]; let y = ((b.y + t * b.v + 1150) % 2300 + 2300) % 2300 - 1150; ppos[i * 3] = b.x + 18 * Math.sin(t * .8 + b.ph); ppos[i * 3 + 1] = y; ppos[i * 3 + 2] = b.z; }
    pgeo.attributes.position.needsUpdate = true;

    ribF.visible = t > 2.2 && t < 5.25;
    if (ribF.visible) {
      showRibbon(ribFa, ei3(rp(t, 4.85, 5.2)), eo3(rp(t, 2.2, 3.3)));
      showRibbon(ribFb, ei3(rp(t, 4.9, 5.24)), eo3(rp(t, 2.45, 3.55)));
      ribF.rotation.set(.08, t * 1.1, .12); ribF.scale.setScalar(1 - .5 * ei3(rp(t, 4.85, 5.24)));
    }
    XE.g.visible = t > 5.3;
    if (XE.g.visible) {
      assembleX(XE, rp(t, 5.32, 5.9), 900);
      XE.g.rotation.set(.12 + .05 * Math.sin(t * 1.7), -.5 + .5 * eo3(rp(t, 5.45, 6.4)) + .2 * Math.sin(Math.max(0, t - 6.2) * 1.6), 0);
      XE.g.position.copy(P(540, 265)).add(new T.Vector3(0, 12 * Math.sin(t * 2), 0));
      XE.g.scale.setScalar(1 + .08 * Math.sin(Math.PI * rp(t, 8.45, 8.75)));
    }
    ringE.g.visible = t > 5.7;
    if (ringE.g.visible) { ringE.g.scale.setScalar(S(back(rp(t, 5.7, 6.15), 2))); ringE.rings[0].rotation.set(1.15 + .2 * Math.sin(t * 2), t * 1.4, .3); ringE.rings[1].rotation.set(1.8 - .2 * Math.sin(t * 1.5), -t * 1.1, -.4); }
    orbE.visible = t > 6.0;
    if (orbE.visible) {
      const inn = back(rp(t, 6.0, 6.5), 1.6);
      orbE.rotation.set(.5, 0, -.2);
      orbsE.forEach((m, i) => { const a = t * 1.6 + i * 2 * Math.PI / 3; const r = 360 * inn; m.position.set(Math.cos(a) * r, 20 * Math.sin(a * 2), Math.sin(a) * r); m.scale.setScalar(S(inn * (.9 + .2 * Math.sin(t * 4 + i)))); });
    }
    confE.mesh.visible = t > 8.45 && t < 10.4;
    if (confE.mesh.visible) placeConfetti(confE, P(540, 700, 150), rp(t, 8.45, 10.4), rp(t, 9.9, 10.38), 420);

    const bf = t > 4.9 && t < 5.3 ? 4 * Math.sin(Math.PI * rp(t, 4.9, 5.3)) : 0;
    cf.style.filter = bf > .05 ? `blur(${bf.toFixed(2)}px)` : "none";
    cb.style.filter = "none";
  }

  function render() {
    const t = tl.time();
    update(t);
    scene.environment = env; clip.normal.set(0, 0, -1); clip.constant = 0;
    cam.layers.set(L_SPLIT); cam.layers.enable(L_BACK);
    rb.render(scene, cam);
    scene.environment = envF; clip.normal.set(0, 0, 1);
    cam.layers.set(L_SPLIT); cam.layers.enable(L_FRONT);
    rf.render(scene, cam);
  }
  tl.eventCallback("onUpdate", render);
  window.__render3d = render;
  render();
})();
