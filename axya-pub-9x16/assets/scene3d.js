/* Couche 3D three.js de la pub Axya Group.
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

  /* ======================= OBJETS PAR SCÈNE ======================= */

  // S1 : X héros + 2 rubans + onde de choc + étincelles
  const X1 = makeX(1, L_SPLIT); scene.add(X1.g);
  const rib1 = new T.Group();
  const rib1a = makeRibbon({ r: 380, y0: -460, y1: 460, turns: 1.6, phase: 0, w: 30, c0: CYAN2, c1: BLUE, bulge: true });
  const rib1b = makeRibbon({ r: 410, y0: 430, y1: -430, turns: 1.3, phase: Math.PI, w: 20, c0: "#ffffff", c1: PURPLE, bulge: true });
  rib1.add(rib1a, rib1b); setLayer(rib1, L_SPLIT); scene.add(rib1);
  const shock1 = new T.Mesh(new T.TorusGeometry(300, 6, 16, 200), glossy(CYAN, { transparent: true, emissive: C(CYAN), emissiveIntensity: .8 }));
  setLayer(shock1, L_BACK); scene.add(shock1);
  const conf1 = makeConfetti(46, [CYAN, BLUE2, PURPLE, SKY, "#ffffff", CYAN2, VIOLET], 20); conf1.mesh.material.clippingPlanes = [clip];
  setLayer(conf1.mesh, L_SPLIT); scene.add(conf1.mesh);

  // S2 : tunnel d'anneaux traversé, qui se pose derrière « demain. »
  const tunnel = new T.Group(); const tunRings = []; const tunCols = [CYAN, BLUE, PURPLE, SKY2, VIOLET, BLUE2];
  for (let i = 0; i < 14; i++) { const m = new T.Mesh(new T.TorusGeometry(360, 16, 20, 160), split(glossy(tunCols[i % tunCols.length], { transparent: true, emissive: C(tunCols[i % tunCols.length]), emissiveIntensity: .35 }))); m.position.z = -i * 430; m.rotation.z = i * .5; tunnel.add(m); tunRings.push(m); }
  tunnel.position.copy(P(540, 960)); setLayer(tunnel, L_SPLIT); scene.add(tunnel);

  // S3 : gyroscope + 8 sphères (les 8 bras d'Axi) autour de la mascotte
  const gyro3 = makeGyro([430, 500], [CYAN, PURPLE], 7); gyro3.g.position.copy(P(540, 1040)); setLayer(gyro3.g, L_SPLIT); scene.add(gyro3.g);
  const orb3 = new T.Group(); orb3.position.copy(P(540, 1040));
  const orbCols = [CYAN, BLUE, PURPLE, SKY2, MAGENTA, BLUE2, CYAN2, ORANGE];
  const orbs = orbCols.map(c => { const m = new T.Mesh(new T.SphereGeometry(30, 40, 28), split(glossy(c, { transparent: true }))); orb3.add(m); return m; });
  setLayer(orb3, L_SPLIT); scene.add(orb3);

  // S4 : objets de la méthode (Explorer, Construire, Mesurer, Faire grandir) sur un socle
  const s4 = new T.Group(); s4.position.copy(P(540, 860)); scene.add(s4);
  const base4 = new T.Mesh(new T.TorusGeometry(250, 9, 16, 200), glossy(CYAN, { emissive: C(CYAN), emissiveIntensity: .6, transparent: true })); base4.rotation.x = Math.PI / 2; base4.position.y = -230; s4.add(base4);
  const base4b = new T.Mesh(new T.TorusGeometry(310, 4, 12, 200), glossy(PURPLE, { emissive: C(PURPLE), emissiveIntensity: .6, transparent: true })); base4b.rotation.x = Math.PI / 2; base4b.position.y = -235; s4.add(base4b);
  // loupe
  const mag = new T.Group();
  const magRing = new T.Mesh(new T.TorusGeometry(120, 30, 28, 120), glossy(CYAN, { emissive: C("#0a6c66"), emissiveIntensity: .3 })); mag.add(magRing);
  const magGlass = new T.Mesh(new T.CircleGeometry(112, 64), new T.MeshPhysicalMaterial({ color: C(SKY), transparent: true, opacity: .28, roughness: .05, metalness: 0, clearcoat: 1, side: T.DoubleSide })); mag.add(magGlass);
  const magH = new T.Mesh(new T.CapsuleGeometry(30, 150, 8, 24), glossy(PURPLE)); magH.position.set(140, -140, 0); magH.rotation.z = Math.PI / 4; mag.add(magH);
  mag.position.set(-20, 30, 0); s4.add(mag);
  // blocs empilés
  const blocks = new T.Group(); const bGeo = new T.BoxGeometry(150, 150, 150, 2, 2, 2);
  const blk = [[-80, -150, BLUE], [80, -150, PURPLE], [0, 2, CYAN]].map(([x, y, c]) => { const m = new T.Mesh(bGeo, glossy(c, { emissive: C(c), emissiveIntensity: .12 })); m.userData.home = new T.Vector3(x, y, 0); blocks.add(m); return m; });
  s4.add(blocks);
  // barres de mesure
  const bars = new T.Group(); const barH = [150, 260, 200, 360], barC = [SKY2, BLUE, PURPLE, CYAN];
  const brs = barH.map((h, i) => { const m = new T.Mesh(new T.CylinderGeometry(42, 42, 1, 40), glossy(barC[i], { emissive: C(barC[i]), emissiveIntensity: .15 })); m.position.x = -165 + i * 110; m.userData.h = h; bars.add(m); return m; });
  s4.add(bars);
  // flèche qui monte
  const arrow = new T.Group();
  const arrS = new T.Mesh(new T.CylinderGeometry(40, 40, 260, 40), glossy(BLUE2, { emissive: C(BLUE), emissiveIntensity: .2 })); arrS.position.y = -40; arrow.add(arrS);
  const arrH = new T.Mesh(new T.ConeGeometry(110, 170, 48), glossy(CYAN, { emissive: C(CYAN), emissiveIntensity: .2 })); arrH.position.y = 170; arrow.add(arrH);
  s4.add(arrow);
  setLayer(s4, L_BACK);

  // S5 : rubans « même énergie » autour des deux cartes de marques
  const rib5 = new T.Group(); rib5.position.copy(P(540, 1020));
  const rib5a = makeRibbon({ r: 520, y0: -560, y1: 560, turns: 1.8, phase: .3, w: 24, c0: CYAN2, c1: PURPLE, bulge: true, n: 320, flat: .6 });
  const rib5b = makeRibbon({ r: 560, y0: 540, y1: -540, turns: 1.4, phase: 2.8, w: 18, c0: "#ffffff", c1: BLUE2, bulge: true, n: 320, flat: .6 });
  rib5.add(rib5a, rib5b); setLayer(rib5, L_SPLIT); scene.add(rib5);

  // S6 : petit X au centre du réseau + anneau
  const X6 = makeX(.42, L_SPLIT); X6.g.position.copy(P(540, 1060)); scene.add(X6.g);
  const ring6 = makeGyro([170, 205], [CYAN, PURPLE], 5); ring6.g.position.copy(P(540, 1060)); setLayer(ring6.g, L_SPLIT); scene.add(ring6.g);

  // S7 : formes brillantes sur le panneau dégradé + confettis
  const shapeDefs = [
    [new T.SphereGeometry(56, 40, 28), "#ffffff", 120, 420], [new T.TorusGeometry(52, 19, 24, 80), "#0a0f3d", 960, 470],
    [new T.CapsuleGeometry(28, 66, 8, 24), CYAN2, 90, 1280], [new T.SphereGeometry(42, 40, 28), "#111766", 990, 1240],
    [new T.TorusGeometry(44, 16, 24, 80), "#ffffff", 930, 1600], [new T.SphereGeometry(64, 40, 28), PURPLE, 150, 1650],
    [new T.BoxGeometry(70, 70, 70), "#ffffff", 560, 300], [new T.SphereGeometry(30, 32, 24), CYAN2, 330, 1500]];
  const shapes = shapeDefs.map(([geo, c, x, y], i) => { const m = new T.Mesh(geo, glossy(c)); m.userData = { home: P(x, y, -120 - (i % 3) * 80), ph: i * 1.3 }; setLayer(m, L_BACK); scene.add(m); return m; });
  const conf7 = makeConfetti(70, ["#ffffff", CYAN2, "#ffffff", "#0a0f3d", SKY, "#ffffff"], 24);
  setLayer(conf7.mesh, L_FRONT); scene.add(conf7.mesh);

  // S9 : X de fin + anneau qui orbite
  const X9 = makeX(.62, L_SPLIT); X9.g.position.copy(P(540, 440)); scene.add(X9.g);
  const ring9 = makeGyro([250], [CYAN], 5); ring9.g.position.copy(P(540, 440)); setLayer(ring9.g, L_SPLIT); scene.add(ring9.g);

  /* ======================= ÉTAT À L'INSTANT t ======================= */
  const cb = document.getElementById("c3b"), cf = document.getElementById("c3f");
  function update(t) {
    // --- poussière permanente (ralentie sur le panneau clair) ---
    for (let i = 0; i < NP; i++) { const b = pbase[i]; let y = ((b.y + t * b.v + 1150) % 2300 + 2300) % 2300 - 1150; ppos[i * 3] = b.x + 18 * Math.sin(t * .8 + b.ph); ppos[i * 3 + 1] = y; ppos[i * 3 + 2] = b.z; }
    pgeo.attributes.position.needsUpdate = true;
    dust.material.opacity = (t > 12.5 && t < 14.0) ? .25 : .85;
    dust.material.size = 13 + (t > 1.9 && t < 2.7 ? 10 * Math.sin(Math.PI * rp(t, 1.9, 2.7)) : 0);

    // --- S1 X héros ---
    X1.g.visible = t < 2.25;
    if (X1.g.visible) {
      assembleX(X1, rp(t, .02, .72), 1100);
      const ex = ei3(rp(t, 1.72, 2.2));
      X1.g.position.copy(P(540, 760)).add(new T.Vector3(0, 30 * Math.sin(t * 2.2), lerp(0, 1650, ex)));
      X1.g.rotation.set(lerp(.25, .1, eo3(rp(t, 0, 1.2))), lerp(-.9, .32, eo3(rp(t, 0, 1.6))) + Math.PI * 1.5 * ex, lerp(.12, -.05, sio(rp(t, 0, 2))));
      X1.g.scale.setScalar(1 + .1 * Math.sin(Math.PI * rp(t, .7, .95)));
    }
    rib1.visible = t > .12 && t < 1.95;
    if (rib1.visible) {
      rib1.position.copy(P(540, 760));
      showRibbon(rib1a, ei3(rp(t, 1.45, 1.9)), eo3(rp(t, .15, 1.1)));
      showRibbon(rib1b, ei3(rp(t, 1.5, 1.93)), eo3(rp(t, .3, 1.2)));
      rib1.rotation.set(.2, t * 1.6, .35);
    }
    shock1.visible = t > .7 && t < 1.35;
    if (shock1.visible) { const x = rp(t, .7, 1.35); shock1.position.copy(P(540, 760, -80)); shock1.scale.setScalar(.4 + 2.4 * eo3(x)); shock1.material.opacity = 1 - x; shock1.rotation.set(.3, .2, 0); }
    conf1.mesh.visible = t > .7 && t < 2.0;
    if (conf1.mesh.visible) placeConfetti(conf1, P(540, 760), rp(t, .7, 2.0), rp(t, 1.65, 2.0), 240);

    // --- S2 tunnel ---
    tunnel.visible = t > 1.9 && t < 3.72;
    if (tunnel.visible) {
      const fly = eo3(rp(t, 1.9, 2.75));
      const out = ei3(rp(t, 3.4, 3.7));
      tunnel.position.z = -900 + 3300 * fly + 120 * rp(t, 2.75, 3.7) + 900 * out;
      const vis = cl(rp(t, 1.9, 2.05));
      tunRings.forEach((m, i) => {
        m.rotation.z = i * .5 + t * (1.2 + .1 * i);
        m.rotation.x = .12 * Math.sin(t * 2 + i);
        const wz = tunnel.position.z + m.position.z;
        m.material.opacity = vis * cl((1950 - wz) / 500) * (1 - out) * lerp(1, cl(-wz / 160), rp(t, 2.4, 2.72)) * lerp(1, .5, rp(t, 2.5, 2.85));
        m.visible = m.material.opacity > .01;
        m.scale.setScalar(1 + .04 * Math.sin(t * 6 + i));
      });
    }

    // --- S3 Axi : gyroscope + 8 sphères ---
    gyro3.g.visible = t > 3.75 && t < 5.85;
    if (gyro3.g.visible) {
      const ex = ei3(rp(t, 5.45, 5.82));
      gyro3.g.scale.setScalar(S(back(rp(t, 3.8, 4.3), 1.8) * (1 + 6 * ex)));
      gyro3.rings[0].rotation.set(1.25 + t * .6, t * .9, 0); gyro3.rings[1].rotation.set(1.9 - t * .5, -t * .7, .4);
      gyro3.rings.forEach(m => { m.material.opacity = 1 - rp(t, 5.6, 5.82); });
    }
    orb3.visible = t > 3.9 && t < 5.6;
    if (orb3.visible) {
      const inn = back(rp(t, 3.95, 4.45), 1.6), ex = ei3(rp(t, 5.3, 5.58));
      orb3.rotation.set(.35, 0, -.18);
      orbs.forEach((m, i) => { const a = t * 1.3 + i * Math.PI / 4; const r = 610 * inn * (1 + 1.2 * ex); m.position.set(Math.cos(a) * r, 40 * Math.sin(a * 2), Math.sin(a) * r); m.scale.setScalar(S((.8 + .3 * Math.sin(t * 4 + i)) * inn * (1 - ex))); });
    }

    // --- S4 méthode ---
    s4.visible = t > 5.65 && t < 8.15;
    if (s4.visible) {
      const ba = back(rp(t, 5.7, 6.1), 1.6) * (1 - ei3(rp(t, 7.9, 8.12)));
      base4.scale.setScalar(S(ba)); base4b.scale.setScalar(S(ba * (1 + .05 * Math.sin(t * 5))));
      base4.material.opacity = base4b.material.opacity = cl(ba);
      s4.rotation.set(.12, 0, 0);
      const step = (a, b) => S(back(rp(t, a, a + .3), 2) * (1 - ei3(rp(t, b - .14, b))));
      // loupe : balaye la scène
      const k0 = step(5.78, 6.38); mag.visible = t < 6.4; mag.scale.setScalar(k0);
      mag.rotation.set(.2 * Math.sin(t * 3), -.6 + 1.2 * sio(rp(t, 5.78, 6.38)), .1); mag.position.x = -20 + 80 * Math.sin((t - 5.78) * 5);
      // blocs : tombent un par un
      blocks.visible = t > 6.3 && t < 6.95;
      if (blocks.visible) { blk.forEach((m, i) => { const x = rp(t, 6.32 + i * .1, 6.6 + i * .1); m.position.copy(m.userData.home); m.position.y += 500 * (1 - eo3(x)); m.scale.setScalar(S(cl(x * 3) * (1 - ei3(rp(t, 6.8, 6.94))))); m.rotation.set(.3, .6 + 2 * (1 - eo3(x)), 0); }); blocks.rotation.y = (t - 6.3) * .8; }
      // barres : poussent
      bars.visible = t > 6.85 && t < 7.5;
      if (bars.visible) { brs.forEach((m, i) => { const h = m.userData.h * back(rp(t, 6.88 + i * .07, 7.2 + i * .07), 1.4) * (1 - ei3(rp(t, 7.35, 7.49))); m.scale.y = S(h); m.position.y = -225 + h / 2; }); bars.rotation.set(0, -.5 + (t - 6.85) * .9, 0); }
      // flèche : monte puis s'envole (transition vers les marques)
      arrow.visible = t > 7.4;
      if (arrow.visible) { const inn = back(rp(t, 7.42, 7.75), 1.8), up = ei3(rp(t, 7.85, 8.12)); arrow.scale.setScalar(S(inn)); arrow.position.y = -60 + 60 * eo3(rp(t, 7.42, 7.8)) + 1500 * up; arrow.rotation.set(0, (t - 7.4) * 4, .15 * Math.sin(t * 5)); }
    }

    // --- S5 rubans autour des marques ---
    rib5.visible = t > 8.15 && t < 10.4;
    if (rib5.visible) {
      showRibbon(rib5a, ei3(rp(t, 10.0, 10.35)), eo3(rp(t, 8.2, 9.0)));
      showRibbon(rib5b, ei3(rp(t, 10.03, 10.38)), eo3(rp(t, 8.35, 9.15)));
      rib5.rotation.set(.08, t * 1.1, .12); rib5.scale.setScalar(1 - .5 * ei3(rp(t, 10.0, 10.38)));
    }

    // --- S6 X central ---
    X6.g.visible = ring6.g.visible = t > 10.35 && t < 12.45;
    if (X6.g.visible) {
      assembleX(X6, rp(t, 10.38, 10.85), 700);
      const pulse = 1 + .12 * Math.sin(Math.PI * rp(t, 12.0, 12.25));
      const ex = ei3(rp(t, 12.22, 12.42));
      X6.g.scale.setScalar(S(pulse * (1 + 8 * ex)));
      X6.g.rotation.set(.15, (t - 10.35) * 1.8, 0);
      X6.mats.forEach(m => { m.opacity = Math.min(m.opacity, 1 - rp(t, 12.3, 12.44)); m.depthWrite = m.opacity > .98; });
      ring6.g.scale.setScalar(S(back(rp(t, 10.6, 11.0), 2) * (1 - ex)));
      ring6.rings[0].rotation.set(1.2 + t * .7, t * 1.1, 0); ring6.rings[1].rotation.set(1.8 - t * .6, -t * .9, .5);
    }

    // --- S7 formes + confettis ---
    const s7 = t > 12.35 && t < 14.25;
    shapes.forEach((m, i) => {
      m.visible = s7; if (!s7) return;
      const inn = back(rp(t, 12.4 + i * .05, 12.85 + i * .05), 2.2), ex = ei3(rp(t, 13.95, 14.22));
      m.position.copy(m.userData.home); m.position.y += 24 * Math.sin((t - 12.4) * 3 + m.userData.ph) + 900 * ex;
      m.rotation.set(t * .9 + i, t * 1.1 + i * .5, i * .3);
      m.scale.setScalar(S(inn));
    });
    conf7.mesh.visible = t > 12.5 && t < 13.9;
    if (conf7.mesh.visible) placeConfetti(conf7, P(540, 820, 150), rp(t, 12.5, 13.9), rp(t, 13.55, 13.88), 520);

    // --- S9 X de fin ---
    X9.g.visible = t > 15.55; ring9.g.visible = t > 16.0;
    if (X9.g.visible) {
      assembleX(X9, rp(t, 15.57, 16.15), 900);
      X9.g.rotation.set(.12 + .05 * Math.sin(t * 1.7), -.5 + .5 * eo3(rp(t, 15.7, 16.6)) + .18 * Math.sin(Math.max(0, t - 16.3) * 1.8), 0);
      X9.g.position.copy(P(540, 440)).add(new T.Vector3(0, 12 * Math.sin(t * 2), 0));
    }
    if (ring9.g.visible) { ring9.g.scale.setScalar(S(back(rp(t, 16.0, 16.45), 2))); ring9.rings[0].rotation.set(1.15 + .2 * Math.sin(t * 2), t * 1.4, .3); }

    // flou de mouvement des canevas sur les passages rapides
    const blurF = t > 1.9 && t < 2.75 ? 3 * Math.sin(Math.PI * rp(t, 1.9, 2.75)) : (t > 5.45 && t < 5.85 ? 4 * Math.sin(Math.PI * rp(t, 5.45, 5.85)) : 0);
    cf.style.filter = blurF > .05 ? `blur(${blurF.toFixed(2)}px)` : "none";
    const blurB = t > 7.85 && t < 8.15 ? 6 * Math.sin(Math.PI * rp(t, 7.85, 8.15)) : 0;
    cb.style.filter = blurB > .05 ? `blur(${blurB.toFixed(2)}px)` : "none";
  }

  function render() {
    const t = tl.time();
    update(t);
    // passe arrière : objets « derrière » + moitié arrière des objets coupés
    scene.environment = env; clip.normal.set(0, 0, -1); clip.constant = 0;
    cam.layers.set(L_SPLIT); cam.layers.enable(L_BACK);
    rb.render(scene, cam);
    // passe avant : objets « devant » + moitié avant des objets coupés
    scene.environment = envF; clip.normal.set(0, 0, 1);
    cam.layers.set(L_SPLIT); cam.layers.enable(L_FRONT);
    rf.render(scene, cam);
  }
  tl.eventCallback("onUpdate", render);
  window.__render3d = render;
  render();
})();
