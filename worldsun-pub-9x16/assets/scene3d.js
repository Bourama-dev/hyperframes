/* Couche 3D three.js de la pub WorldSun.
 * Deux canevas WebGL : #c3b (derrière les éléments HTML) et #c3f (devant).
 * Les objets « coupés » (rubans, anneaux) sont dessinés moitié derrière / moitié devant
 * grâce à un plan de coupe z = 0 : ils s'enroulent autour du titre et du logo.
 * Tout est calculé à partir du temps de la timeline GSAP : rendu identique à chaque image
 * (le rendu HyperFrames utilise plusieurs workers en parallèle).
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
  const sio = x => -(Math.cos(Math.PI * x) - 1) / 2;
  const back = (x, s = 1.70158) => { if (x <= 0) return 0; const c = s + 1; return 1 + c * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };
  const lerp = (a, b, x) => a + (b - a) * x;
  const P = (x, y, z = 0) => new T.Vector3(x - W / 2, H / 2 - y, z);
  function rng(seed) { return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  const R = rng(17122026);
  const C = h => new T.Color(h);
  const S = v => Math.max(1e-3, v);

  /* ---------- charte WorldSun ---------- */
  const GOLD = "#f5a31a", GOLD2 = "#ffc93c", ORANGE = "#f08c10", LEAF = "#70b020", LIME = "#90c010", GREEN = "#497e1f", GLOBE = "#00a0d0", TEAL = "#003050", CREAM = "#fff3d6";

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
  const hemi = new T.HemisphereLight(0xcfe8ff, 0xffd9a0, 1.0); scene.add(hemi);
  const key = new T.DirectionalLight(0xfff1d6, 1.8); key.position.set(-500, 1100, 1400); scene.add(key);
  const rim = new T.DirectionalLight(C(GOLD2), 1.2); rim.position.set(900, -300, -500); scene.add(rim);
  [hemi, key, rim].forEach(l => l.layers.enableAll());

  const L_SPLIT = 1, L_BACK = 2, L_FRONT = 3;
  const clip = new T.Plane(new T.Vector3(0, 0, -1), 0);
  const setLayer = (o, l) => o.traverse(c => c.layers.set(l));
  const glossy = (color, o = {}) => new T.MeshPhysicalMaterial(Object.assign({ color, roughness: .24, metalness: .1, clearcoat: 1, clearcoatRoughness: .15 }, o));
  const split = m => { m.clippingPlanes = [clip]; return m; };
  const canvasTex = (w, h, draw) => { const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h); const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; return t; };
  const dotTex = canvasTex(64, 64, (x) => { const g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, "#fff"); g.addColorStop(.4, "#ffffffaa"); g.addColorStop(1, "#fff0"); x.fillStyle = g; x.fillRect(0, 0, 64, 64); });
  const haloTex = canvasTex(256, 256, (x) => { const g = x.createRadialGradient(128, 128, 0, 128, 128, 128); g.addColorStop(0, "#fff6d8"); g.addColorStop(.25, "#ffd56acc"); g.addColorStop(.55, "#f5a31a44"); g.addColorStop(1, "#f5a31a00"); x.fillStyle = g; x.fillRect(0, 0, 256, 256); });

  /* ---------- soleil : noyau brillant, halo, rayons qui tournent ---------- */
  function makeSun(o = {}) {
    const g = new T.Group();
    const core = new T.Mesh(new T.SphereGeometry(o.r || 110, 64, 48), new T.MeshPhysicalMaterial({ toneMapped: false, color: C("#ffb000"), emissive: C("#ff7a00"), emissiveIntensity: .35, roughness: .35, clearcoat: 1, clearcoatRoughness: .2, transparent: true }));
    g.add(core);
    const halos = [2.6, 4.2, 6.5].map((k, i) => { const s = new T.Sprite(new T.SpriteMaterial({ map: haloTex, transparent: true, depthWrite: false, blending: T.AdditiveBlending, opacity: [.9, .55, .3][i] })); s.scale.setScalar((o.r || 110) * k); s.position.z = -20; g.add(s); return s; });
    const rays = new T.Group(); const N = o.rays || 16;
    const rayGeo = (() => { const s = new T.Shape(); s.moveTo(-16, 0); s.lineTo(16, 0); s.lineTo(3, 1); s.lineTo(-3, 1); s.lineTo(-16, 0); return new T.ShapeGeometry(s); })();
    for (let i = 0; i < N; i++) {
      const m = new T.Mesh(rayGeo, new T.MeshBasicMaterial({ color: C(i % 2 ? GOLD2 : GOLD), transparent: true, opacity: .85, depthWrite: false, side: T.DoubleSide }));
      const pivot = new T.Group(); pivot.rotation.z = i / N * Math.PI * 2; m.position.y = (o.r || 110) * 1.25; m.userData.len = (o.len || 260) * (i % 2 ? .62 : 1); m.scale.set(1, m.userData.len, 1);
      pivot.add(m); rays.add(pivot);
    }
    rays.position.z = -30; g.add(rays);
    return { g, core, halos, rays };
  }
  function setSunRays(sun, k, t) { sun.rays.children.forEach((p, i) => { const m = p.children[0]; m.scale.set(1 + .2 * Math.sin(t * 5 + i), S(m.userData.len * k * (1 + .15 * Math.sin(t * 4 + i * 1.7))), 1); m.material.opacity = .85 * cl(k * 2); }); }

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
    const mesh = new T.Mesh(geo, split(glossy(0xffffff, { vertexColors: true, side: T.DoubleSide, transparent: true, roughness: .3, emissive: C("#a85a00"), emissiveIntensity: .35 })));
    mesh.userData.N = N; return mesh;
  }
  const showRibbon = (m, tail, head) => { const N = m.userData.N; const s = Math.floor(tail * N), e = Math.ceil(head * N); m.geometry.setDrawRange(s * 6, Math.max(0, e - s) * 6); m.visible = e > s; };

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

  /* ---------- nuage de particules lumineuses générique ---------- */
  function makePoints(n, size, colors, blending = T.AdditiveBlending) {
    const pos = new Float32Array(n * 3), col = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { const c = C(colors[i % colors.length]); col.set([c.r, c.g, c.b], i * 3); }
    const geo = new T.BufferGeometry(); geo.setAttribute("position", new T.BufferAttribute(pos, 3)); geo.setAttribute("color", new T.BufferAttribute(col, 3));
    const pts = new T.Points(geo, new T.PointsMaterial({ size, map: dotTex, vertexColors: true, transparent: true, depthWrite: false, blending }));
    return { pts, pos, geo, n };
  }
  const hide = (pp, i) => pp.pos.set([0, 0, -99999], i * 3);
  const bez = (a, c, b, u) => new T.Vector3().copy(a).multiplyScalar((1 - u) * (1 - u)).addScaledVector(c, 2 * u * (1 - u)).addScaledVector(b, u * u);

  /* ---------- poussière dorée permanente (fond vivant) ---------- */
  const NP = 260, dust = makePoints(NP, 12, [GOLD2, "#ffffff", GOLD, "#fff2c4"]); const pbase = [];
  for (let i = 0; i < NP; i++) pbase.push({ x: (R() - .5) * 1500, y: (R() - .5) * 2300, z: -1400 + R() * 1200, v: 18 + R() * 60, ph: R() * 6 });
  setLayer(dust.pts, L_BACK); scene.add(dust.pts);

  /* ======================= OBJETS PAR SCÈNE ======================= */

  // S1-S2 : le soleil héros
  const sun = makeSun({ r: 115, rays: 18, len: 280 }); setLayer(sun.g, L_BACK); scene.add(sun.g);
  const ringA = new T.Mesh(new T.TorusGeometry(230, 7, 16, 200), new T.MeshBasicMaterial({ color: C(GOLD2), transparent: true, depthWrite: false }));
  const ringB = new T.Mesh(new T.TorusGeometry(230, 4, 16, 200), new T.MeshBasicMaterial({ color: C("#ffffff"), transparent: true, depthWrite: false }));
  setLayer(ringA, L_BACK); setLayer(ringB, L_BACK); scene.add(ringA, ringB);
  const rib1 = new T.Group();
  const rib1a = makeRibbon({ r: 330, y0: -420, y1: 420, turns: 1.6, phase: 0, w: 34, c0: GOLD2, c1: ORANGE, bulge: true });
  const rib1b = makeRibbon({ r: 360, y0: 400, y1: -400, turns: 1.3, phase: Math.PI, w: 22, c0: "#ffffff", c1: LIME, bulge: true });
  rib1.add(rib1a, rib1b); setLayer(rib1, L_SPLIT); scene.add(rib1);
  const conf1 = makeConfetti(40, [GOLD, GOLD2, LEAF, LIME, "#ffffff", GLOBE], 20); conf1.mesh.material.clippingPlanes = [clip];
  setLayer(conf1.mesh, L_SPLIT); scene.add(conf1.mesh);

  // S2 : panneau solaire qui s'assemble cellule par cellule
  const cellTex = canvasTex(256, 256, (x, w, h) => {
    const g = x.createLinearGradient(0, 0, w, h); g.addColorStop(0, "#1d4fa8"); g.addColorStop(.5, "#12347a"); g.addColorStop(1, "#0d2758"); x.fillStyle = g; x.fillRect(0, 0, w, h);
    x.strokeStyle = "#9db8ec66"; x.lineWidth = 3; for (let k = 1; k < 4; k++) { x.beginPath(); x.moveTo(k * w / 4, 0); x.lineTo(k * w / 4, h); x.stroke(); }
    x.strokeStyle = "#c8d8f540"; x.lineWidth = 1.5; for (let k = 1; k < 12; k++) { x.beginPath(); x.moveTo(0, k * h / 12); x.lineTo(w, k * h / 12); x.stroke(); }
    x.strokeStyle = "#e9f0ff"; x.lineWidth = 8; x.strokeRect(4, 4, w - 8, h - 8);
  });
  const panel = new T.Group(); panel.position.copy(P(540, 930)); const cells = [];
  const COLS = 4, ROWS = 6, CS = 120, GAP = 8, PW = COLS * (CS + GAP), PH = ROWS * (CS + GAP);
  const cellGeo = new T.BoxGeometry(CS, CS, 12);
  for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) {
    const mat = new T.MeshPhysicalMaterial({ map: cellTex, color: 0xffffff, roughness: .18, metalness: .35, clearcoat: 1, clearcoatRoughness: .08, emissive: C(GOLD2), emissiveIntensity: 0 });
    const m = new T.Mesh(cellGeo, mat);
    const home = new T.Vector3(-PW / 2 + CS / 2 + GAP / 2 + c * (CS + GAP), PH / 2 - CS / 2 - GAP / 2 - r * (CS + GAP), 0);
    const a = R() * Math.PI * 2;
    m.userData = { home, from: new T.Vector3(Math.cos(a) * (700 + R() * 500), Math.sin(a) * (900 + R() * 500), 300 + R() * 900), rot: new T.Vector3(R() * 6 - 3, R() * 6 - 3, R() * 4 - 2), d: (r + c) / (ROWS + COLS - 2) };
    panel.add(m); cells.push(m);
  }
  const frameMat = glossy("#dfe5ee", { metalness: .85, roughness: .25 });
  const frame = new T.Group();
  [[0, PH / 2 + 10, PW + 36, 20], [0, -PH / 2 - 10, PW + 36, 20], [PW / 2 + 10, 0, 20, PH + 36], [-PW / 2 - 10, 0, 20, PH + 36]].forEach(([x, y, w, h]) => { const m = new T.Mesh(new T.BoxGeometry(w, h, 26), frameMat); m.position.set(x, y, -4); frame.add(m); });
  panel.add(frame); setLayer(panel, L_BACK); scene.add(panel);
  // photons : grains de lumière qui descendent du soleil vers les cellules
  const NPH = 140, phot = makePoints(NPH, 30, [GOLD2, "#ffffff", GOLD, "#fff2c4"]); const photD = [];
  for (let i = 0; i < NPH; i++) photD.push({ t0: 2.35 + R() * 2.3, dur: .38 + R() * .25, cell: Math.floor(R() * COLS * ROWS), sx: (R() - .5) * 120, bend: (R() - .5) * 360 });
  setLayer(phot.pts, L_BACK); scene.add(phot.pts);

  // S4 : boîtier MyLight (batterie virtuelle), jauge, flux d'énergie, neige
  const box = new T.Group(); box.position.copy(P(540, 820));
  const bshape = (() => { const w = 320, h = 410, r = 60, s = new T.Shape(); s.moveTo(-w / 2 + r, -h / 2); s.lineTo(w / 2 - r, -h / 2); s.quadraticCurveTo(w / 2, -h / 2, w / 2, -h / 2 + r); s.lineTo(w / 2, h / 2 - r); s.quadraticCurveTo(w / 2, h / 2, w / 2 - r, h / 2); s.lineTo(-w / 2 + r, h / 2); s.quadraticCurveTo(-w / 2, h / 2, -w / 2, h / 2 - r); s.lineTo(-w / 2, -h / 2 + r); s.quadraticCurveTo(-w / 2, -h / 2, -w / 2 + r, -h / 2); return s; })();
  const bgeo = new T.ExtrudeGeometry(bshape, { depth: 70, bevelEnabled: true, bevelThickness: 14, bevelSize: 12, bevelSegments: 6, curveSegments: 16 }); bgeo.center();
  const boxBody = new T.Mesh(bgeo, glossy("#f6f8fb", { roughness: .2 })); box.add(boxBody);
  const faceTex = canvasTex(512, 660, (x, w, h) => {
    const r = 70; x.beginPath(); x.moveTo(r, 0); x.arcTo(w, 0, w, h, r); x.arcTo(w, h, 0, h, r); x.arcTo(0, h, 0, 0, r); x.arcTo(0, 0, w, 0, r); x.closePath();
    const g = x.createLinearGradient(0, 0, w, h); g.addColorStop(0, "#5cc6ee"); g.addColorStop(.55, "#1f9bd7"); g.addColorStop(1, "#1580c0"); x.fillStyle = g; x.fill();
    x.fillStyle = "#ffffff22"; x.beginPath(); x.ellipse(w * .15, h * .1, w * .7, h * .25, -.5, 0, Math.PI * 2); x.fill();
    x.fillStyle = "#fff"; x.beginPath(); x.arc(110, h - 120, 38, 0, Math.PI * 2); x.fill();
    x.fillStyle = "#1f9bd7"; x.font = "700 40px Poppins, sans-serif"; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText("m", 110, h - 122);
    x.fillStyle = "#fff"; x.font = "600 62px Poppins, sans-serif"; x.textAlign = "left"; x.fillText("mylight", 168, h - 118);
  });
  const face = new T.Mesh(new T.PlaneGeometry(286, 368), new T.MeshPhysicalMaterial({ map: faceTex, transparent: true, roughness: .25, clearcoat: 1, emissive: C("#1f9bd7"), emissiveIntensity: 0 }));
  face.position.z = 50; box.add(face);
  setLayer(box, L_BACK); scene.add(box);
  const NSEG = 44, gauge = new T.Group(); gauge.position.copy(P(540, 820)); const segs = [];
  for (let i = 0; i < NSEG; i++) { const a = Math.PI / 2 - i / NSEG * Math.PI * 2; const m = new T.Mesh(new T.BoxGeometry(14, 44, 14), glossy("#ffffff", { transparent: true, emissive: C(GOLD2), emissiveIntensity: 0 })); m.position.set(Math.cos(a) * 335, Math.sin(a) * 335, 0); m.rotation.z = a - Math.PI / 2; gauge.add(m); segs.push(m); }
  setLayer(gauge, L_BACK); scene.add(gauge);
  const sun4 = makeSun({ r: 72, rays: 14, len: 150 }); setLayer(sun4.g, L_BACK); scene.add(sun4.g);
  const NE = 90, eDay = makePoints(NE, 34, [GOLD2, "#ffffff", GOLD]), eNight = makePoints(NE, 30, ["#ffffff", "#8fd8ff", GOLD2]); const eD = [];
  for (let i = 0; i < NE; i++) eD.push({ o: R(), dur: .55 + R() * .3, w: (R() - .5) * 160 });
  setLayer(eDay.pts, L_BACK); setLayer(eNight.pts, L_FRONT); scene.add(eDay.pts, eNight.pts);
  const NS = 170, snow = makePoints(NS, 24, ["#ffffff", "#eaf6ff"], T.NormalBlending); const sD = [];
  for (let i = 0; i < NS; i++) sD.push({ x: (R() - .5) * 1300, y0: 1100 + R() * 1300, z: -300 + R() * 700, v: 260 + R() * 220, ph: R() * 6 });
  setLayer(snow.pts, L_FRONT); scene.add(snow.pts);

  // S6 : confettis des macarons
  const conf6a = makeConfetti(52, [GOLD2, LIME, "#ffffff", GLOBE, ORANGE], 22); setLayer(conf6a.mesh, L_FRONT); scene.add(conf6a.mesh);
  const conf6b = makeConfetti(52, ["#ffffff", GOLD, LIME, GLOBE], 22); setLayer(conf6b.mesh, L_FRONT); scene.add(conf6b.mesh);

  // S8 : rayons de soleil derrière le logo, anneau en orbite, ruban qui l'enveloppe, confettis
  const sun8 = makeSun({ r: 230, rays: 22, len: 150 }); sun8.core.visible = false; setLayer(sun8.g, L_BACK); scene.add(sun8.g);
  const ring8 = new T.Mesh(new T.TorusGeometry(350, 9, 20, 220), split(glossy(GOLD2, { transparent: true, emissive: C(ORANGE), emissiveIntensity: .45, metalness: .5 })));
  setLayer(ring8, L_SPLIT); scene.add(ring8);
  const rib8 = new T.Group();
  const rib8a = makeRibbon({ r: 360, y0: -330, y1: 330, turns: 1.7, phase: .5, w: 30, c0: GOLD2, c1: LIME, bulge: true, n: 300 });
  const rib8b = makeRibbon({ r: 390, y0: 320, y1: -320, turns: 1.4, phase: 2.6, w: 20, c0: "#ffffff", c1: GOLD, bulge: true, n: 300 });
  rib8.add(rib8a, rib8b); setLayer(rib8, L_SPLIT); scene.add(rib8);
  const conf8 = makeConfetti(60, [GOLD2, LIME, "#ffffff", GLOBE, ORANGE, LEAF], 22); setLayer(conf8.mesh, L_FRONT); scene.add(conf8.mesh);

  /* ======================= ÉTAT À L'INSTANT t ======================= */
  const cb = document.getElementById("c3b"), cf = document.getElementById("c3f");
  const tmp = new T.Vector3();
  function update(t) {
    // --- poussière permanente ---
    for (let i = 0; i < NP; i++) { const b = pbase[i]; let y = ((b.y + t * b.v + 1150) % 2300 + 2300) % 2300 - 1150; dust.pos.set([b.x + 18 * Math.sin(t * .8 + b.ph), y, b.z], i * 3); }
    dust.geo.attributes.position.needsUpdate = true;
    const onCream = (t > 6.0 && t < 8.75) || (t > 14.45 && t < 17.4) || (t > 21.5 && t < 22.75);
    dust.pts.material.opacity = onCream ? .35 : .8;

    // --- S1-S2 soleil héros ---
    sun.g.visible = t < 6.0;
    if (sun.g.visible) {
      const rise = back(rp(t, 0, .9), 1.4), up = sio(rp(t, 1.85, 2.5));
      const y = lerp(lerp(1800, 760, rise), 330, up);
      sun.g.position.copy(P(540, y, -200));
      const k = lerp(1, .66, up) * (1 + .06 * Math.sin(Math.PI * rp(t, .85, 1.1)));
      sun.g.scale.setScalar(S(k * cl(t * 3 + .2)));
      sun.rays.rotation.z = -t * .45;
      setSunRays(sun, eo3(rp(t, .35, 1.0)) * (1 + .25 * Math.sin(Math.PI * rp(t, 4.3, 5.0))), t);
      sun.core.material.emissiveIntensity = .35 + .4 * Math.sin(Math.PI * rp(t, 4.3, 5.0));
      const fade = 1 - rp(t, 5.55, 5.9);
      sun.core.material.opacity = fade; sun.halos.forEach((h, i) => h.material.opacity = [.9, .55, .3][i] * fade);
    }
    ringA.visible = ringB.visible = t > .8 && t < 1.6;
    if (ringA.visible) { const x = rp(t, .8, 1.45), x2 = rp(t, .9, 1.6); ringA.position.copy(P(540, 760, -150)); ringB.position.copy(P(540, 760, -150)); ringA.scale.setScalar(.5 + 2.6 * eo3(x)); ringB.scale.setScalar(.5 + 3.2 * eo3(x2)); ringA.material.opacity = 1 - x; ringB.material.opacity = (1 - x2) * .9; }
    rib1.visible = t > .12 && t < 2.0;
    if (rib1.visible) {
      rib1.position.copy(P(540, 1000));
      showRibbon(rib1a, ei3(rp(t, 1.5, 1.95)), eo3(rp(t, .15, 1.1)));
      showRibbon(rib1b, ei3(rp(t, 1.55, 1.98)), eo3(rp(t, .3, 1.2)));
      rib1.rotation.set(.22, t * 1.6, .3);
    }
    conf1.mesh.visible = t > .8 && t < 2.1;
    if (conf1.mesh.visible) placeConfetti(conf1, P(540, 760), rp(t, .8, 2.1), rp(t, 1.75, 2.1), 260);

    // --- S2 panneau ---
    panel.visible = t > 2.5 && t < 6.0;
    if (panel.visible) {
      const fly = ei3(rp(t, 5.5, 5.95));
      panel.position.copy(P(540, lerp(930, 900, fly), lerp(0, 1650, fly)));
      panel.rotation.set(lerp(-.62 + .05 * Math.sin(t * 1.3), 0, eo3(rp(t, 5.3, 5.8))), lerp(.42, -.18, sio(rp(t, 2.6, 5.3))), lerp(.06, 0, rp(t, 2.6, 4.5)));
      cells.forEach((m, i) => {
        const u = d => m.userData.d;
        const x = rp(t, 2.6 + m.userData.d * 1.0, 3.25 + m.userData.d * 1.0), e = back(x, 1.2);
        m.position.lerpVectors(m.userData.from, m.userData.home, eo3(x));
        m.position.z += 30 * Math.sin(Math.PI * x);
        m.rotation.set(m.userData.rot.x * (1 - e), m.userData.rot.y * (1 - e), m.userData.rot.z * (1 - eo3(x)));
        m.scale.setScalar(S(cl(x * 4)));
        // vague dorée : la cellule « reçoit » le soleil
        const wave = Math.exp(-Math.pow((t - 4.35 - m.userData.d * .55) / .14, 2));
        const glow = .55 * rp(t, 4.4, 5.0) * (1 - rp(t, 5.4, 5.7));
        m.material.emissiveIntensity = .9 * wave + glow;
      });
      frame.scale.setScalar(S(back(rp(t, 3.55, 4.0), 1.6)));
    }
    phot.pts.visible = t > 2.3 && t < 5.2;
    if (phot.pts.visible) {
      panel.updateMatrixWorld(true);
      const src = P(540, 330, -180);
      for (let i = 0; i < NPH; i++) {
        const p = photD[i], u = rp(t, p.t0, p.t0 + p.dur);
        if (u <= 0 || u >= 1) { hide(phot, i); continue; }
        const dst = cells[p.cell].getWorldPosition(tmp).clone();
        const a = src.clone(); a.x += p.sx;
        const c = a.clone().lerp(dst, .5); c.x += p.bend;
        const q = bez(a, c, dst, ei3(u) * .3 + u * .7);
        phot.pos.set([q.x, q.y, q.z], i * 3);
      }
      phot.geo.attributes.position.needsUpdate = true;
    }

    // --- S4 boîtier MyLight ---
    box.visible = gauge.visible = t > 8.85 && t < 14.4;
    if (box.visible) {
      const inn = back(rp(t, 8.88, 9.4), 1.6), ex = ei3(rp(t, 14.05, 14.38));
      box.scale.setScalar(S(inn * (1 - ex * .8)));
      box.position.copy(P(540, 820 - 900 * ex, 0));
      box.rotation.set(.1 + .05 * Math.sin(t * 1.4), lerp(-1.6, 0, eo3(rp(t, 8.88, 9.6))) + .32 * Math.sin((t - 9) * 1.1), .04 * Math.sin(t * 1.7));
      const charge = rp(t, 9.5, 12.3), drain = rp(t, 12.9, 14.0);
      face.material.emissiveIntensity = .15 + .35 * Math.sin(Math.PI * rp(t, 12.2, 12.6)) + .2 * (charge - drain);
      gauge.position.copy(box.position); gauge.scale.setScalar(S(back(rp(t, 9.05, 9.5), 1.8) * (1 - ex)));
      gauge.rotation.set(0, 0, -.02 * t);
      segs.forEach((m, i) => {
        const on = cl(charge * NSEG - i) * (1 - cl(drain * NSEG - (NSEG - 1 - i)));
        m.material.emissiveIntensity = .9 * on; m.material.color.set(on > .5 ? GOLD2 : "#ffffff"); m.material.opacity = .45 + .55 * on;
        m.scale.y = 1 + .35 * on * (1 + Math.sin(t * 8 + i * .4)) * .5;
      });
    }
    sun4.g.visible = t > 9.0 && t < 13.0;
    if (sun4.g.visible) {
      const inn = back(rp(t, 9.0, 9.5), 1.6), set = sio(rp(t, 12.35, 12.95));
      sun4.g.position.copy(P(lerp(210, 120, set), lerp(300, 1450, set), -250));
      sun4.g.scale.setScalar(S(inn * (1 - .4 * set)));
      sun4.rays.rotation.z = -t * .6; setSunRays(sun4, inn * (1 - set), t);
      sun4.core.material.opacity = 1 - rp(t, 12.6, 12.95);
    }
    eDay.pts.visible = t > 9.3 && t < 12.6;
    if (eDay.pts.visible) {
      const a = P(210, 300, -200), b = box.position.clone(), c = P(220, 760, 100);
      for (let i = 0; i < NE; i++) { const p = eD[i]; const t0 = 9.35 + p.o * 2.7, u = rp(t, t0, t0 + p.dur); if (u <= 0 || u >= 1) { hide(eDay, i); continue; } const cc = c.clone(); cc.x += p.w; const q = bez(a, cc, b, eio(u)); eDay.pos.set([q.x, q.y, q.z], i * 3); }
      eDay.geo.attributes.position.needsUpdate = true;
    }
    eNight.pts.visible = t > 12.8 && t < 14.15;
    if (eNight.pts.visible) {
      const a = box.position.clone(), b = P(895, 1170, 0), c = P(820, 860, 150);
      for (let i = 0; i < NE; i++) { const p = eD[i]; const t0 = 12.85 + p.o * 1.0, u = rp(t, t0, t0 + p.dur * .7); if (u <= 0 || u >= 1) { hide(eNight, i); continue; } const cc = c.clone(); cc.y += p.w * .6; const q = bez(a, cc, b, eio(u)); eNight.pos.set([q.x, q.y, q.z], i * 3); }
      eNight.geo.attributes.position.needsUpdate = true;
    }
    snow.pts.visible = t > 13.2 && t < 14.45;
    if (snow.pts.visible) {
      const f = rp(t, 13.2, 13.5) * (1 - rp(t, 14.2, 14.45));
      for (let i = 0; i < NS; i++) { const s = sD[i]; const y = s.y0 - (t - 13.2) * s.v * 2.2; snow.pos.set([s.x + 30 * Math.sin(t * 2 + s.ph), y - 960 + 960, s.z], i * 3); }
      snow.geo.attributes.position.needsUpdate = true; snow.pts.material.opacity = .9 * f;
    }

    // --- S6 confettis ---
    conf6a.mesh.visible = t > 17.85 && t < 19.0;
    if (conf6a.mesh.visible) placeConfetti(conf6a, P(540, 860, 80), rp(t, 17.85, 19.0), rp(t, 18.7, 19.0), 300);
    conf6b.mesh.visible = t > 19.1 && t < 20.2;
    if (conf6b.mesh.visible) placeConfetti(conf6b, P(540, 860, 80), rp(t, 19.1, 20.2), rp(t, 19.9, 20.2), 300);

    // --- S8 fin ---
    sun8.g.visible = t > 22.85;
    if (sun8.g.visible) {
      const inn = back(rp(t, 22.9, 23.5), 1.5);
      sun8.g.position.copy(P(540, 600, -300)); sun8.g.scale.setScalar(S(inn));
      sun8.rays.rotation.z = -(t - 22.85) * .35; setSunRays(sun8, inn, t);
    }
    ring8.visible = t > 23.2;
    if (ring8.visible) { ring8.position.copy(P(540, 600)); ring8.scale.setScalar(S(back(rp(t, 23.2, 23.7), 2))); ring8.rotation.set(1.2 + .12 * Math.sin(t * 1.5), .35 * Math.sin(t * .9), t * .4); }
    rib8.visible = t > 22.95 && t < 24.9;
    if (rib8.visible) {
      rib8.position.copy(P(540, 600));
      showRibbon(rib8a, ei3(rp(t, 24.3, 24.85)), eo3(rp(t, 22.95, 23.9)));
      showRibbon(rib8b, ei3(rp(t, 24.35, 24.9)), eo3(rp(t, 23.1, 24.0)));
      rib8.rotation.set(.25, t * 1.4, .25);
    }
    conf8.mesh.visible = t > 23.05 && t < 24.6;
    if (conf8.mesh.visible) placeConfetti(conf8, P(540, 600, 60), rp(t, 23.05, 24.6), rp(t, 24.2, 24.6), 320);

    // flou de mouvement des canevas sur les passages rapides
    const blurB = (t > 5.5 && t < 5.95 ? 6 * Math.sin(Math.PI * rp(t, 5.5, 5.95)) : 0) + (t > 1.85 && t < 2.5 ? 3 * Math.sin(Math.PI * rp(t, 1.85, 2.5)) : 0) + (t > 14.0 && t < 14.4 ? 5 * Math.sin(Math.PI * rp(t, 14.0, 14.4)) : 0);
    cb.style.filter = blurB > .05 ? `blur(${blurB.toFixed(2)}px)` : "none";
  }
  function eio(x) { return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; }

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
