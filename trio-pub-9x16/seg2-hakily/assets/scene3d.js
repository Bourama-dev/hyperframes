/* Couche 3D three.js de la partie Hakily (24 s).
 * Même principe que les pubs Axya et CléAvenir : deux canevas WebGL, #c3b derrière le HTML et #c3f devant,
 * et un plan de coupe z = 0 pour que rubans et anneaux s'enroulent autour du téléphone, de la chouette et des cartes.
 * L'état est calculé à partir de tl.time() : chaque image est identique d'un rendu à l'autre.
 */
(function () {
  const T = window.THREE;
  const W = 1080, H = 1920, D = 2000;
  const tl = window.__timelines.main;

  const cl = x => Math.max(0, Math.min(1, x));
  const rp = (t, a, b) => cl((t - a) / (b - a));
  const eo3 = x => 1 - Math.pow(1 - x, 3);
  const ei3 = x => x * x * x;
  const sio = x => -(Math.cos(Math.PI * x) - 1) / 2;
  const back = (x, s = 1.70158) => { if (x <= 0) return 0; const c = s + 1; return 1 + c * Math.pow(x - 1, 3) + s * Math.pow(x - 1, 2); };
  const lerp = (a, b, x) => a + (b - a) * x;
  const P = (x, y, z = 0) => new T.Vector3(x - W / 2, H / 2 - y, z);
  function rng(seed) { return function () { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  const R = rng(4242);
  const C = h => new T.Color(h);
  const S = v => Math.max(1e-3, v);

  /* ---------- charte Hakily (CSS de hakily.fr) ---------- */
  const INK = "#0a1430", BLUE = "#3366ff", BLUE2 = "#2f80ff", MID = "#1597f0", SKY = "#0e9fe0", CYAN = "#14c8e6", RED = "#e5484d", RED2 = "#d93a3f", MIST = "#8790ad";
  // CléAvenir pour le tunnel de sortie
  const INDIGO = "#4F46E5", VIOLET = "#7C3AED", PINK = "#EC4899";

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
  const key = new T.DirectionalLight(0xffffff, 1.6); key.position.set(-600, 900, 1500); scene.add(key);
  const rimC = new T.DirectionalLight(C(CYAN), 1.2); rimC.position.set(900, -400, -500); scene.add(rimC);
  const rimB = new T.DirectionalLight(C(BLUE), 1.1); rimB.position.set(-900, -200, -400); scene.add(rimB);
  [key, rimC, rimB].forEach(l => l.layers.enableAll());

  const L_SPLIT = 1, L_BACK = 2, L_FRONT = 3;
  const clip = new T.Plane(new T.Vector3(0, 0, -1), 0);
  const setLayer = (o, l) => o.traverse(c => c.layers.set(l));
  const glossy = (color, o = {}) => new T.MeshPhysicalMaterial(Object.assign({ color, roughness: .22, metalness: .08, clearcoat: 1, clearcoatRoughness: .12 }, o));
  const split = m => { m.clippingPlanes = [clip]; return m; };

  /* ---------- briques ---------- */
  function makeRibbon(o) {
    const N = o.n || 260, pos = new Float32Array((N + 1) * 6), col = new Float32Array((N + 1) * 6), idx = [];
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
    const mesh = new T.Mesh(geo, split(glossy(0xffffff, { vertexColors: true, side: T.DoubleSide, transparent: true, roughness: .28 })));
    mesh.userData.N = N; return mesh;
  }
  const showRibbon = (m, tail, head) => { const N = m.userData.N; const s = Math.floor(tail * N), e = Math.ceil(head * N); m.geometry.setDrawRange(s * 6, Math.max(0, e - s) * 6); m.visible = e > s; };
  function makeGyro(radii, colors, tube) {
    const g = new T.Group();
    const rings = radii.map((r, i) => { const m = new T.Mesh(new T.TorusGeometry(r, tube, 24, 220), split(glossy(colors[i], { transparent: true, emissive: C(colors[i]), emissiveIntensity: .15 }))); g.add(m); return m; });
    return { g, rings };
  }
  function makeConfetti(n, colors, size) {
    const mesh = new T.InstancedMesh(new T.BoxGeometry(size, size * .5, 2), new T.MeshStandardMaterial({ roughness: .4, metalness: .2, side: T.DoubleSide }), n);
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
      dummy.position.copy(origin).addScaledVector(p.dir, p.dist * eo3(cl(tau * 1.7))); dummy.position.y -= grav * tau * tau;
      dummy.rotation.set(p.spin.x * tau, p.spin.y * tau, p.spin.z * tau);
      dummy.scale.setScalar(S(p.s * (1 - fade) * cl(tau * 8)));
      dummy.updateMatrix(); cf.mesh.setMatrixAt(i, dummy.matrix);
    });
    cf.mesh.instanceMatrix.needsUpdate = true;
  }
  const ringMat = (c, k = .3) => glossy(c, { transparent: true, emissive: C(c), emissiveIntensity: k });

  /* ---------- poussière permanente (bleue, visible sur le papier) ---------- */
  const dotTex = (() => { const c = document.createElement("canvas"); c.width = c.height = 64; const x = c.getContext("2d"); const g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, "#fff"); g.addColorStop(.5, "#ffffffaa"); g.addColorStop(1, "#fff0"); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new T.CanvasTexture(c); })();
  const NP = 220, ppos = new Float32Array(NP * 3), pcol = new Float32Array(NP * 3), pbase = [];
  for (let i = 0; i < NP; i++) { pbase.push({ x: (R() - .5) * 1500, y: (R() - .5) * 2300, z: -1400 + R() * 1200, v: 20 + R() * 70, ph: R() * 6 }); const c = C([BLUE, CYAN, SKY, BLUE2][i % 4]); pcol.set([c.r, c.g, c.b], i * 3); }
  const pgeo = new T.BufferGeometry(); pgeo.setAttribute("position", new T.BufferAttribute(ppos, 3)); pgeo.setAttribute("color", new T.BufferAttribute(pcol, 3));
  const dust = new T.Points(pgeo, new T.PointsMaterial({ size: 11, map: dotTex, vertexColors: true, transparent: true, opacity: .55, depthWrite: false }));
  setLayer(dust, L_BACK); scene.add(dust);

  /* ======================= OBJETS ======================= */
  // B1 : ondes concentriques (« toujours joignable ») + 2 rubans autour du titre
  const rip1 = new T.Group(); rip1.position.copy(P(540, 1000));
  const rip1R = [0, 1, 2, 3, 4].map(i => { const c = [BLUE, CYAN, MID, SKY, BLUE2][i]; const m = new T.Mesh(new T.TorusGeometry(260, 7, 16, 200), ringMat(c, .35)); rip1.add(m); return m; });
  setLayer(rip1, L_BACK); scene.add(rip1);
  const rib1 = new T.Group(); rib1.position.copy(P(540, 1000));
  const rib1a = makeRibbon({ r: 470, y0: -380, y1: 380, turns: 1.5, phase: 0, w: 30, c0: CYAN, c1: BLUE, bulge: true });
  const rib1b = makeRibbon({ r: 500, y0: 360, y1: -360, turns: 1.2, phase: Math.PI, w: 18, c0: "#ffffff", c1: MID, bulge: true });
  rib1.add(rib1a, rib1b); setLayer(rib1, L_SPLIT); scene.add(rib1);

  // B2 : ondes rouges derrière le téléphone qui sonne
  const rip2 = new T.Group(); rip2.position.copy(P(540, 1110, -60));
  const rip2R = [0, 1, 2, 3].map(i => { const m = new T.Mesh(new T.TorusGeometry(300, 8, 16, 200), ringMat(i % 2 ? RED2 : RED, .45)); rip2.add(m); return m; });
  setLayer(rip2, L_BACK); scene.add(rip2);

  // B3 : gyroscope + 6 sphères autour de la chouette
  const gyro3 = makeGyro([420, 490], [BLUE, CYAN], 8); gyro3.g.position.copy(P(540, 1040)); setLayer(gyro3.g, L_SPLIT); scene.add(gyro3.g);
  const orb3 = new T.Group(); orb3.position.copy(P(540, 1040));
  const orbs = [BLUE, CYAN, SKY, BLUE2, MID, "#ffffff"].map(c => { const m = new T.Mesh(new T.SphereGeometry(30, 40, 28), split(glossy(c, { transparent: true }))); orb3.add(m); return m; });
  setLayer(orb3, L_SPLIT); scene.add(orb3);

  // B4-B5 : 3 rubans autour du téléphone + ondes cyan au décroché
  const rib4 = new T.Group(); rib4.position.copy(P(540, 1110));
  const rib4a = makeRibbon({ r: 390, y0: -560, y1: 560, turns: 1.7, phase: .4, w: 28, c0: BLUE, c1: CYAN, bulge: true, n: 320, flat: .7 });
  const rib4b = makeRibbon({ r: 430, y0: 540, y1: -540, turns: 1.3, phase: 2.6, w: 20, c0: "#ffffff", c1: BLUE2, bulge: true, n: 320, flat: .7 });
  const rib4c = makeRibbon({ r: 360, y0: -300, y1: 380, turns: .9, phase: 4.4, w: 14, c0: SKY, c1: "#ffffff", bulge: true, n: 240, flat: .7 });
  rib4.add(rib4a, rib4b, rib4c); setLayer(rib4, L_SPLIT); scene.add(rib4);
  const rip4 = new T.Group(); rip4.position.copy(P(540, 1110, -80));
  const rip4R = [0, 1, 2].map(i => { const m = new T.Mesh(new T.TorusGeometry(300, 9, 16, 200), ringMat(i % 2 ? CYAN : BLUE, .45)); rip4.add(m); return m; });
  setLayer(rip4, L_BACK); scene.add(rip4);

  // B6 : confettis à l'arrivée du SMS
  const conf6 = makeConfetti(54, [BLUE, CYAN, SKY, "#ffffff", BLUE2, INK], 20); conf6.mesh.material.clippingPlanes = [clip];
  setLayer(conf6.mesh, L_SPLIT); scene.add(conf6.mesh);

  // B7 : ondes de choc (rouge puis bleue) derrière la carte urgence
  const shock7 = [RED, BLUE, CYAN].map(c => { const m = new T.Mesh(new T.TorusGeometry(300, 10, 16, 200), ringMat(c, .6)); setLayer(m, L_BACK); scene.add(m); return m; });

  // B8 : objets des 4 étapes sur un socle lumineux
  const s8 = new T.Group(); s8.position.copy(P(540, 880)); scene.add(s8);
  const base8 = new T.Mesh(new T.TorusGeometry(250, 9, 16, 200), ringMat(CYAN, .6)); base8.rotation.x = Math.PI / 2; base8.position.y = -240; s8.add(base8);
  const base8b = new T.Mesh(new T.TorusGeometry(310, 4, 12, 200), ringMat(BLUE, .6)); base8b.rotation.x = Math.PI / 2; base8b.position.y = -245; s8.add(base8b);
  // 01 Disponibilité : une horloge
  const clk = new T.Group();
  const clkR = new T.Mesh(new T.TorusGeometry(150, 26, 28, 120), glossy(BLUE)); clk.add(clkR);
  const clkF = new T.Mesh(new T.CylinderGeometry(140, 140, 16, 64), glossy("#ffffff", { roughness: .35 })); clkF.rotation.x = Math.PI / 2; clk.add(clkF);
  const hand1 = new T.Mesh(new T.CapsuleGeometry(12, 90, 6, 16), glossy(INK)); const hand2 = new T.Mesh(new T.CapsuleGeometry(10, 60, 6, 16), glossy(CYAN));
  const h1g = new T.Group(); hand1.position.y = 45; h1g.add(hand1); h1g.position.z = 20; const h2g = new T.Group(); hand2.position.y = 30; h2g.add(hand2); h2g.position.z = 26;
  clk.add(h1g, h2g); s8.add(clk);
  // 02 Qualification : un entonnoir qui trie
  const fun = new T.Group();
  const funC = new T.Mesh(new T.CylinderGeometry(170, 40, 200, 64, 1, true), glossy(BLUE2, { side: T.DoubleSide })); funC.position.y = 40; fun.add(funC);
  const funT = new T.Mesh(new T.CylinderGeometry(40, 40, 110, 40), glossy(CYAN)); funT.position.y = -110; fun.add(funT);
  const funB = [0, 1, 2].map(i => { const m = new T.Mesh(new T.SphereGeometry(34, 32, 20), glossy([CYAN, BLUE, "#ffffff"][i])); fun.add(m); return m; });
  s8.add(fun);
  // 03 Transmission : un avion en papier
  const plane = new T.Group();
  const ps = new T.Shape(); ps.moveTo(-170, -60); ps.lineTo(190, 0); ps.lineTo(-170, 90); ps.lineTo(-90, 10); ps.lineTo(-170, -60);
  const planeM = new T.Mesh(new T.ExtrudeGeometry(ps, { depth: 18, bevelEnabled: true, bevelSize: 6, bevelThickness: 6, bevelSegments: 3 }), glossy("#ffffff", { roughness: .3 }));
  const planeK = new T.Mesh(new T.ExtrudeGeometry((() => { const s = new T.Shape(); s.moveTo(-90, 10); s.lineTo(190, 0); s.lineTo(-120, -30); s.lineTo(-90, 10); return s; })(), { depth: 22, bevelEnabled: false }), glossy(BLUE));
  planeK.position.z = 10; plane.add(planeM, planeK); s8.add(plane);
  // 04 Accompagnement : deux anneaux qui s'enlacent
  const duo = new T.Group();
  const duoA = new T.Mesh(new T.TorusGeometry(110, 30, 28, 120), glossy(BLUE)); duoA.position.x = -70;
  const duoB = new T.Mesh(new T.TorusGeometry(110, 30, 28, 120), glossy(CYAN)); duoB.position.x = 70; duoB.rotation.y = Math.PI / 2;
  duo.add(duoA, duoB); s8.add(duo);
  setLayer(s8, L_BACK);

  // B9 : ruban autour du carrousel
  const rib9 = new T.Group(); rib9.position.copy(P(540, 1080));
  const rib9a = makeRibbon({ r: 560, y0: -440, y1: 440, turns: 1.6, phase: 1.2, w: 26, c0: CYAN, c1: BLUE, bulge: true, n: 300, flat: .5 });
  rib9.add(rib9a); setLayer(rib9, L_SPLIT); scene.add(rib9);

  // B10 : formes brillantes sur le panneau + confettis
  const shapeDefs = [
    [new T.SphereGeometry(56, 40, 28), "#ffffff", 140, 420], [new T.TorusGeometry(52, 19, 24, 80), INK, 950, 470],
    [new T.CapsuleGeometry(28, 66, 8, 24), "#ffffff", 100, 1300], [new T.SphereGeometry(42, 40, 28), INK, 980, 1260],
    [new T.TorusGeometry(44, 16, 24, 80), "#ffffff", 920, 1620], [new T.SphereGeometry(64, 40, 28), "#7fe9ff", 160, 1660],
    [new T.BoxGeometry(70, 70, 70), "#ffffff", 560, 330], [new T.SphereGeometry(30, 32, 24), INK, 340, 1520]];
  const shapes = shapeDefs.map(([geo, c, x, y], i) => { const m = new T.Mesh(geo, glossy(c)); m.userData = { home: P(x, y, -120 - (i % 3) * 80), ph: i * 1.3 }; setLayer(m, L_FRONT); scene.add(m); return m; });
  const conf10 = makeConfetti(70, ["#ffffff", "#7fe9ff", "#ffffff", INK, "#ffffff"], 24);
  setLayer(conf10.mesh, L_FRONT); scene.add(conf10.mesh);

  // B11 : anneau qui orbite autour de la chouette
  const gyro11 = makeGyro([330], [CYAN], 7); gyro11.g.position.copy(P(540, 1060)); setLayer(gyro11.g, L_SPLIT); scene.add(gyro11.g);

  // B12 : tunnel d'anneaux, du bleu Hakily au dégradé CléAvenir
  const tunnel = new T.Group(); const tun = [];
  const tcols = [BLUE, MID, CYAN, INDIGO, VIOLET, PINK, INDIGO, VIOLET, PINK, "#00B4D8", VIOLET, PINK, INDIGO, PINK];
  for (let i = 0; i < 14; i++) { const m = new T.Mesh(new T.TorusGeometry(380, 18, 20, 160), split(ringMat(tcols[i], .4))); m.position.z = -i * 420; tunnel.add(m); tun.push(m); }
  tunnel.position.copy(P(540, 960)); setLayer(tunnel, L_SPLIT); scene.add(tunnel);

  /* ======================= ÉTAT À L'INSTANT t ======================= */
  const cbk = document.getElementById("c3b"), cfr = document.getElementById("c3f");
  function ripple(rings, t, t0, period, maxS, baseOp) {
    rings.forEach((m, i) => {
      const ph = ((t - t0) / period + i / rings.length) % 1;
      const on = t >= t0;
      m.visible = on; if (!on) return;
      m.scale.setScalar(S(.35 + maxS * eo3(ph)));
      m.material.opacity = baseOp * (1 - ph) * cl(ph * 6);
    });
  }
  function update(t) {
    for (let i = 0; i < NP; i++) { const b = pbase[i]; const y = ((b.y + t * b.v + 1150) % 2300 + 2300) % 2300 - 1150; ppos[i * 3] = b.x + 18 * Math.sin(t * .8 + b.ph); ppos[i * 3 + 1] = y; ppos[i * 3 + 2] = b.z; }
    pgeo.attributes.position.needsUpdate = true;
    dust.visible = !(t > 18.05 && t < 19.9);

    // B1
    rip1.visible = t > .3 && t < 2.0;
    if (rip1.visible) { rip1.rotation.set(1.1 + .1 * Math.sin(t * 2), .25, 0); ripple(rip1R, t, .3, 1.0, 2.6, 1 - rp(t, 1.75, 2.0)); }
    rib1.visible = t > .45 && t < 2.0;
    if (rib1.visible) {
      showRibbon(rib1a, ei3(rp(t, 1.55, 1.95)), eo3(rp(t, .45, 1.3)));
      showRibbon(rib1b, ei3(rp(t, 1.6, 1.98)), eo3(rp(t, .6, 1.4)));
      rib1.rotation.set(.18, t * 1.6, .3);
    }
    // B2
    rip2.visible = t > 2.35 && t < 3.95;
    if (rip2.visible) { rip2.rotation.set(.15, -.2, 0); ripple(rip2R, t, 2.35, .7, 1.7, (1 - rp(t, 3.6, 3.9)) * .9); }
    // B3
    gyro3.g.visible = t > 4.0 && t < 6.0;
    if (gyro3.g.visible) {
      const ex = ei3(rp(t, 5.65, 5.98));
      gyro3.g.scale.setScalar(S(back(rp(t, 4.05, 4.55), 1.8) * (1 + 5 * ex)));
      gyro3.rings[0].rotation.set(1.25 + t * .6, t * .9, 0); gyro3.rings[1].rotation.set(1.9 - t * .5, -t * .7, .4);
      gyro3.rings.forEach(m => { m.material.opacity = 1 - rp(t, 5.75, 5.98); });
    }
    orb3.visible = t > 4.15 && t < 5.8;
    if (orb3.visible) {
      const inn = back(rp(t, 4.15, 4.6), 1.6), ex = ei3(rp(t, 5.5, 5.78));
      orb3.rotation.set(.35, 0, -.18);
      orbs.forEach((m, i) => { const a = t * 1.4 + i * Math.PI / 3; const r = 600 * inn * (1 + 1.2 * ex); m.position.set(Math.cos(a) * r, 40 * Math.sin(a * 2), Math.sin(a) * r); m.scale.setScalar(S((.85 + .3 * Math.sin(t * 4 + i)) * inn * (1 - ex))); });
    }
    // B4-B5
    rib4.visible = t > 6.1 && t < 9.95;
    if (rib4.visible) {
      showRibbon(rib4a, ei3(rp(t, 9.55, 9.9)), eo3(rp(t, 6.1, 7.0)));
      showRibbon(rib4b, ei3(rp(t, 9.6, 9.93)), eo3(rp(t, 6.25, 7.15)));
      showRibbon(rib4c, ei3(rp(t, 9.5, 9.85)), eo3(rp(t, 7.9, 8.6)));
      rib4.rotation.set(.1, t * 1.0, .1 * Math.sin(t));
      rib4.scale.setScalar(1 + .6 * ei3(rp(t, 9.6, 9.95)));
    }
    rip4.visible = t > 6.95 && t < 9.8;
    if (rip4.visible) { rip4.rotation.set(.1, .2, 0); ripple(rip4R, t, 6.95, .9, 1.8, (1 - rp(t, 9.4, 9.8)) * .8); }
    // B6
    conf6.mesh.visible = t > 10.15 && t < 11.75;
    if (conf6.mesh.visible) placeConfetti(conf6, P(540, 1000), rp(t, 10.15, 11.75), rp(t, 11.4, 11.75), 320);
    // B7
    shock7.forEach((m, i) => {
      const t0 = [12.45, 13.05, 13.2][i];
      m.visible = t > t0 && t < t0 + .7;
      if (m.visible) { const x = rp(t, t0, t0 + .7); m.position.copy(P(540, 1010, -100)); m.scale.setScalar(.4 + 2.6 * eo3(x)); m.material.opacity = 1 - x; m.rotation.set(.35, .15, 0); }
    });
    // B8
    s8.visible = t > 14.0 && t < 16.0;
    if (s8.visible) {
      const ba = back(rp(t, 14.02, 14.4), 1.6) * (1 - ei3(rp(t, 15.78, 15.98)));
      base8.scale.setScalar(S(ba)); base8b.scale.setScalar(S(ba * (1 + .05 * Math.sin(t * 5))));
      base8.material.opacity = base8b.material.opacity = cl(ba);
      s8.rotation.set(.12, 0, 0);
      const step = (a, b) => S(back(rp(t, a, a + .24), 2.2) * (1 - ei3(rp(t, b - .1, b))));
      clk.visible = t < 14.52; clk.scale.setScalar(step(14.05, 14.52)); clk.rotation.set(.15, -.5 + 1.0 * sio(rp(t, 14.05, 14.5)), 0);
      h1g.rotation.z = -t * 9; h2g.rotation.z = -t * 2;
      fun.visible = t > 14.5 && t < 15.02; fun.scale.setScalar(step(14.55, 15.02)); fun.rotation.set(.25, (t - 14.5) * 3, 0);
      funB.forEach((m, i) => { const u = ((t - 14.55) * 2.2 + i / 3) % 1; m.position.set(Math.cos(i * 2.1 + t * 4) * 90 * (1 - u), 200 - 330 * u, Math.sin(i * 2.1 + t * 4) * 90 * (1 - u)); m.scale.setScalar(S(1 - .5 * u)); });
      plane.visible = t > 15.0 && t < 15.52; plane.scale.setScalar(step(15.05, 15.52));
      plane.position.set(-120 + 260 * sio(rp(t, 15.05, 15.5)), -20 + 90 * Math.sin(rp(t, 15.05, 15.5) * Math.PI), 0); plane.rotation.set(.3 + .2 * Math.sin(t * 6), -.4, .15);
      duo.visible = t > 15.5; duo.scale.setScalar(step(15.55, 16.0)); duo.rotation.set(.3, (t - 15.5) * 2.4, .1);
    }
    // B9
    rib9.visible = t > 16.1 && t < 18.0;
    if (rib9.visible) { showRibbon(rib9a, ei3(rp(t, 17.6, 17.95)), eo3(rp(t, 16.1, 16.9))); rib9.rotation.set(.12, -t * 1.2, .1); }
    // B10
    const s10 = t > 18.05 && t < 19.95;
    shapes.forEach((m, i) => {
      m.visible = s10; if (!s10) return;
      const inn = back(rp(t, 18.1 + i * .05, 18.55 + i * .05), 2.2), ex = ei3(rp(t, 19.65, 19.92));
      m.position.copy(m.userData.home); m.position.y += 24 * Math.sin((t - 18.1) * 3 + m.userData.ph) + 900 * ex;
      m.rotation.set(t * .9 + i, t * 1.1 + i * .5, i * .3); m.scale.setScalar(S(inn));
    });
    conf10.mesh.visible = t > 18.2 && t < 19.6;
    if (conf10.mesh.visible) placeConfetti(conf10, P(540, 880, 150), rp(t, 18.2, 19.6), rp(t, 19.25, 19.58), 520);
    // B11
    gyro11.g.visible = t > 20.2 && t < 22.05;
    if (gyro11.g.visible) { gyro11.g.scale.setScalar(S(back(rp(t, 20.25, 20.7), 2) * (1 - ei3(rp(t, 21.85, 22.05))))); gyro11.rings[0].rotation.set(1.2 + .2 * Math.sin(t * 2), t * 1.5, .3); }
    // B12 : le tunnel arrive, on le traverse, flash blanc
    tunnel.visible = t > 22.85;
    if (tunnel.visible) {
      const fly = rp(t, 22.85, 24.0);
      tunnel.position.z = -1800 + 5400 * Math.pow(fly, 1.5);
      tun.forEach((m, i) => {
        m.rotation.z = i * .5 + t * (1.2 + .1 * i); m.rotation.x = .1 * Math.sin(t * 2 + i);
        const wz = tunnel.position.z + m.position.z;
        m.material.opacity = cl((1950 - wz) / 500) * cl(rp(t, 22.85, 23.1) * 1.2) * cl((wz + 6000) / 1500);
        m.visible = m.material.opacity > .01;
      });
    }
    // flou de mouvement sur les passages rapides
    const fast = (a, b, k) => (t > a && t < b ? k * Math.sin(Math.PI * rp(t, a, b)) : 0);
    const bf = fast(5.65, 6.05, 4) + fast(9.6, 10.0, 4) + fast(23.2, 24.0, 5);
    cfr.style.filter = bf > .05 ? `blur(${bf.toFixed(2)}px)` : "none";
    const bb = fast(15.8, 16.05, 5);
    cbk.style.filter = bb > .05 ? `blur(${bb.toFixed(2)}px)` : "none";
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
