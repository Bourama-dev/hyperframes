/* Couche 3D three.js de la pub CléAvenir.
 * Deux canevas WebGL : #c3b (derrière les éléments HTML) et #c3f (devant).
 * Les objets « coupés » (rubans, anneaux) sont dessinés moitié derrière / moitié devant
 * grâce à un plan de coupe z = 0 : ils s'enroulent vraiment autour du téléphone et de Cléo.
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
  const R = rng(1216);
  const C = h => new T.Color(h);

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
  scene.environment = env;
  // le second rendu a besoin de sa propre copie de l'environnement
  const envF = new T.PMREMGenerator(rf).fromScene(new window.RoomEnvironment(), 0.04).texture;
  const cam = new T.PerspectiveCamera(2 * Math.atan(H / 2 / D) * 180 / Math.PI, W / H, 10, 9000);
  cam.position.set(0, 0, D);
  const key = new T.DirectionalLight(0xffffff, 1.6); key.position.set(-600, 900, 1500); key.layers.enableAll(); scene.add(key);
  const rim = new T.DirectionalLight(0xF5D0FE, 1.0); rim.position.set(800, -300, -600); rim.layers.enableAll(); scene.add(rim);

  const L_SPLIT = 1, L_BACK = 2, L_FRONT = 3;
  const clip = new T.Plane(new T.Vector3(0, 0, -1), 0);
  const setLayer = (o, l) => o.traverse(c => c.layers.set(l));
  const glossy = (color, o = {}) => new T.MeshPhysicalMaterial(Object.assign({ color, roughness: .26, metalness: .05, clearcoat: .8, clearcoatRoughness: .2 }, o));
  const split = m => { m.clippingPlanes = [clip]; return m; };

  /* ---------- logo-arbre CléAvenir en 3D ---------- */
  const RED = C("#FF4757"), PURPLE = C("#A020F0");
  function makeTree(k) {
    const g = new T.Group();
    const L = (x, y, z = 0) => new T.Vector3((x - 256) * k, (280 - y) * k, z * k);
    const yBot = (280 - 450) * k, yTop = (280 - 100) * k;
    const tubeMat = glossy(0xffffff, { vertexColors: true, transparent: true });
    const segs = [[L(256, 430), L(256, 180)], [L(256, 330), L(150, 240, 70)], [L(256, 280), L(380, 200, -70)], [L(256, 230), L(200, 130, -50)], [L(256, 180), L(350, 100, 50)]];
    const TS = 28, RS = 20, rad = 20 * k;
    const tubes = segs.map(([a, b]) => {
      const geo = new T.TubeGeometry(new T.LineCurve3(a, b), TS, rad, RS, false);
      const pos = geo.attributes.position, col = new Float32Array(pos.count * 3), c = new T.Color();
      for (let i = 0; i < pos.count; i++) { c.copy(RED).lerp(PURPLE, cl((pos.getY(i) - yBot) / (yTop - yBot))); col.set([c.r, c.g, c.b], i * 3); }
      geo.setAttribute("color", new T.BufferAttribute(col, 3));
      const mesh = new T.Mesh(geo, tubeMat); g.add(mesh);
      const cap = new T.Mesh(new T.SphereGeometry(rad, 24, 16), tubeMat); g.add(cap);
      const capCol = new T.Color().copy(RED).lerp(PURPLE, cl((b.y - yBot) / (yTop - yBot)));
      cap.material = glossy(capCol, { transparent: true });
      return { mesh, geo, cap, a, b, idx: geo.index.count };
    });
    const rootMat = glossy("#FF5866", { transparent: true });
    const root = new T.Mesh(new T.SphereGeometry(45 * k, 40, 28), rootMat); root.position.copy(L(256, 430)); g.add(root);
    const leafDefs = [[150, 240, 70, "#1DD1A1"], [380, 200, -70, "#1DD1A1"], [200, 130, -50, "#2ED573"], [350, 100, 50, "#2ED573"]];
    const leaves = leafDefs.map(([x, y, z, c]) => { const m = new T.Mesh(new T.SphereGeometry(42 * k, 40, 28), glossy(c, { transparent: true })); m.position.copy(L(x, y, z)); g.add(m); return m; });
    const mats = [tubeMat, rootMat, ...tubes.map(t => t.cap.material), ...leaves.map(l => l.material)];
    return { g, tubes, root, leaves, mats, TS, RS };
  }
  function growTree(tr, gs, rootS, leafS, opacity) {
    tr.tubes.forEach((tb, i) => {
      const gg = gs[i]; const n = Math.round(gg * tr.TS) * tr.RS * 6;
      tb.geo.setDrawRange(0, n); tb.mesh.visible = gg > 0;
      tb.cap.visible = gg > 0; tb.cap.position.copy(tb.a).lerp(tb.b, Math.round(gg * tr.TS) / tr.TS);
    });
    tr.root.scale.setScalar(Math.max(1e-3, rootS)); tr.root.visible = rootS > 0;
    tr.leaves.forEach((l, i) => { l.scale.setScalar(Math.max(1e-3, leafS[i])); l.visible = leafS[i] > 0; });
    tr.mats.forEach(m => { m.opacity = opacity; m.depthWrite = opacity > .98; });
  }

  /* ---------- ruban plat qui s'enroule (hélice) ---------- */
  function makeRibbon(o) {
    const N = o.n || 240, pos = new Float32Array((N + 1) * 2 * 3), col = new Float32Array((N + 1) * 2 * 3), idx = [];
    const f = u => { const a = u * Math.PI * 2 * o.turns + o.phase; const r = o.r * (o.bulge ? 0.82 + 0.3 * Math.sin(Math.PI * u) : 1); return new T.Vector3(r * Math.cos(a), lerp(o.y0, o.y1, u), r * Math.sin(a)); };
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
    const mesh = new T.Mesh(geo, split(glossy(0xffffff, { vertexColors: true, side: T.DoubleSide, transparent: true, roughness: .32 })));
    mesh.userData.N = N; return mesh;
  }
  const showRibbon = (m, tail, head) => { const N = m.userData.N; const s = Math.floor(tail * N), e = Math.ceil(head * N); m.geometry.setDrawRange(s * 6, Math.max(0, e - s) * 6); m.visible = e > s; };

  /* ---------- anneaux type gyroscope ---------- */
  function makeGyro(radii, colors, tube) {
    const g = new T.Group();
    const rings = radii.map((r, i) => { const m = new T.Mesh(new T.TorusGeometry(r, tube, 24, 200), split(glossy(colors[i], { transparent: true }))); g.add(m); return m; });
    return { g, rings };
  }

  /* ---------- confettis 3D (instanciés) ---------- */
  function makeConfetti(n, colors, size) {
    const geo = new T.BoxGeometry(size, size * .5, 2);
    const mesh = new T.InstancedMesh(geo, new T.MeshStandardMaterial({ roughness: .45, metalness: .1, side: T.DoubleSide }), n);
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
      dummy.scale.setScalar(Math.max(1e-3, p.s * (1 - fade) * cl(tau * 8)));
      dummy.updateMatrix(); cf.mesh.setMatrixAt(i, dummy.matrix);
    });
    cf.mesh.instanceMatrix.needsUpdate = true;
  }

  /* ======================= OBJETS PAR SCÈNE ======================= */

  // S1 : arbre héros + 2 rubans + confettis
  const tree1 = makeTree(1.094); tree1.g.position.copy(P(540, 726)); setLayer(tree1.g, L_BACK); scene.add(tree1.g);
  const rib1 = new T.Group(); rib1.position.copy(P(540, 726));
  const rib1a = makeRibbon({ r: 330, y0: -430, y1: 430, turns: 1.5, phase: 0, w: 30, c0: "#EC4899", c1: "#7C3AED", bulge: true });
  const rib1b = makeRibbon({ r: 360, y0: 400, y1: -400, turns: 1.3, phase: Math.PI, w: 22, c0: "#FFFFFF", c1: "#C4B5FD", bulge: true });
  rib1.add(rib1a, rib1b); setLayer(rib1, L_SPLIT); scene.add(rib1);
  const conf1 = makeConfetti(44, ["#EC4899", "#7C3AED", "#4F46E5", "#00B4D8", "#1DD1A1", "#2ED573", "#FF4757", "#E91E8C"], 22); conf1.mesh.material.clippingPlanes = [clip];
  setLayer(conf1.mesh, L_SPLIT); scene.add(conf1.mesh);
  // feuille qui fonce vers la caméra (transition vers le disque de Cléo)
  const flyMat = glossy("#1DD1A1", { emissive: C("#1DD1A1"), emissiveIntensity: 0 });
  const fly = new T.Mesh(new T.SphereGeometry(42 * 1.094, 48, 32), flyMat); setLayer(fly, L_FRONT); scene.add(fly);
  let flyFrom = new T.Vector3();

  // S2 : anneaux autour du disque de Cléo
  const gyro2 = makeGyro([410, 455], ["#EC4899", "#00B4D8"], 7); gyro2.g.position.copy(P(540, 860)); setLayer(gyro2.g, L_SPLIT); scene.add(gyro2.g);

  // S3 : rubans autour du téléphone + anneaux qui pulsent derrière
  const rib3 = new T.Group(); rib3.position.copy(P(540, 1075));
  const rib3a = makeRibbon({ r: 420, y0: -720, y1: 720, turns: 1.7, phase: .4, w: 40, c0: "#E91E8C", c1: "#7C3AED", bulge: true, n: 300 });
  const rib3b = makeRibbon({ r: 450, y0: 700, y1: -700, turns: 1.4, phase: 2.6, w: 26, c0: "#FFFFFF", c1: "#F9A8D4", bulge: true, n: 300 });
  const rib3c = makeRibbon({ r: 470, y0: -640, y1: 640, turns: 2.1, phase: 4.4, w: 12, c0: "#00B4D8", c1: "#4F46E5", bulge: true, n: 300 });
  rib3.add(rib3a, rib3b, rib3c); setLayer(rib3, L_SPLIT); scene.add(rib3);
  const pulse3 = new T.Group(); pulse3.position.copy(P(540, 1075, -260));
  const pulseRings = ["#7C3AED", "#EC4899", "#00B4D8"].map(c => { const m = new T.Mesh(new T.TorusGeometry(400, 7, 16, 160), glossy(c, { transparent: true })); pulse3.add(m); return m; });
  setLayer(pulse3, L_BACK); scene.add(pulse3);

  // Tunnel d'anneaux (passage téléphone -> analyse)
  const tunnel = new T.Group();
  const tunRings = []; const tunCols = ["#EC4899", "#7C3AED", "#00B4D8", "#4F46E5"];
  for (let i = 0; i < 11; i++) { const m = new T.Mesh(new T.TorusGeometry(330, 20, 20, 120), glossy(tunCols[i % 4], { transparent: true })); m.position.z = -i * 430; m.rotation.z = i * .5; tunnel.add(m); tunRings.push(m); }
  tunnel.position.copy(P(540, 960)); setLayer(tunnel, L_FRONT); scene.add(tunnel);

  // S4 : gyroscope autour de Cléo + poussière de données
  const gyro4 = makeGyro([400, 465, 530], ["#00B4D8", "#EC4899", "#7C3AED"], 7); gyro4.g.position.copy(P(540, 1000)); setLayer(gyro4.g, L_SPLIT); scene.add(gyro4.g);
  const dotTex = (() => { const c = document.createElement("canvas"); c.width = c.height = 64; const x = c.getContext("2d"); const g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, "#fff"); g.addColorStop(.5, "#ffffffaa"); g.addColorStop(1, "#fff0"); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new T.CanvasTexture(c); })();
  const NP = 320, ppos = new Float32Array(NP * 3), pcol = new Float32Array(NP * 3), pbase = [];
  for (let i = 0; i < NP; i++) { const b = { x: (R() - .5) * 1300, y: (R() - .5) * 1900, z: -700 + R() * 600, v: 60 + R() * 160 }; pbase.push(b); const c = C(R() < .5 ? "#00B4D8" : (R() < .5 ? "#EC4899" : "#A5B4FC")); pcol.set([c.r, c.g, c.b], i * 3); }
  const pgeo = new T.BufferGeometry(); pgeo.setAttribute("position", new T.BufferAttribute(ppos, 3)); pgeo.setAttribute("color", new T.BufferAttribute(pcol, 3));
  const pts = new T.Points(pgeo, new T.PointsMaterial({ size: 16, map: dotTex, vertexColors: true, transparent: true, depthWrite: false, blending: T.AdditiveBlending }));
  pts.position.copy(P(540, 1000)); setLayer(pts, L_BACK); scene.add(pts);

  // S5 : carrousel 3D de fiches métiers (textures dessinées en canvas)
  const CW = 430, CH = 560, CR = 720;
  const ICONS = {
    sante: "M12 21s-7-4.5-9.3-9A5 5 0 0 1 12 6a5 5 0 0 1 9.3 6C19 16.5 12 21 12 21z", num: "M8 8l-4 4 4 4M16 8l4 4-4 4M13.5 5l-3 14",
    bat: "M3 11l9-7 9 7M5 10v10h14V10M10 20v-6h4v6", com: "M5 8h14l-1 12H6zM9 8a3 3 0 0 1 6 0", art: "M4 20l4-1L19 8l-3-3L5 16zM14 7l3 3",
    env: "M5 19c8 1 14-5 14-14-9 0-15 6-14 14zM5 19l7-7", tra: "M3 7h11v9H3zM14 10h4l3 3v3h-7", edu: "M2 9l10-5 10 5-10 5zM6 11v5c3 2.5 9 2.5 12 0v-5"
  };
  const JOBS = [["Santé", "sante", "#EC4899"], ["Numérique", "num", "#4F46E5"], ["Bâtiment", "bat", "#FF4757"], ["Commerce", "com", "#7C3AED"], ["Design", "art", "#E91E8C"], ["Environnement", "env", "#1DD1A1"], ["Transport", "tra", "#00B4D8"], ["Éducation", "edu", "#2ED573"]];
  const rr = (x, X, Y, w, h, r) => { x.beginPath(); x.moveTo(X + r, Y); x.arcTo(X + w, Y, X + w, Y + h, r); x.arcTo(X + w, Y + h, X, Y + h, r); x.arcTo(X, Y + h, X, Y, r); x.arcTo(X, Y, X + w, Y, r); x.closePath(); };
  const cardTex = [], backTex = (() => { const c = document.createElement("canvas"); c.width = CW * 2; c.height = CH * 2; const x = c.getContext("2d"); x.fillStyle = "#EEF0FA"; rr(x, 0, 0, c.width, c.height, 80); x.fill(); const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; return t; })();
  function drawCard(i) {
    const [name, ic, col] = JOBS[i]; const c = cardTex[i].image, x = c.getContext("2d"), s = 2;
    x.clearRect(0, 0, c.width, c.height);
    x.fillStyle = "#ffffff"; rr(x, 0, 0, c.width, c.height, 80); x.fill();
    x.strokeStyle = "#E7E9F3"; x.lineWidth = 4; rr(x, 2, 2, c.width - 4, c.height - 4, 78); x.stroke();
    x.fillStyle = col; rr(x, 34 * s, 34 * s, 92 * s, 92 * s, 28 * s); x.fill();
    x.save(); x.translate(34 * s + 19 * s, 34 * s + 19 * s); x.scale(2.25 * s, 2.25 * s); x.strokeStyle = "#fff"; x.lineWidth = 2.4; x.lineCap = "round"; x.lineJoin = "round"; x.stroke(new Path2D(ICONS[ic])); x.restore();
    x.fillStyle = "#0F172A"; x.font = `900 ${(name.length > 10 ? 38 : 50) * s}px Outfit, sans-serif`; x.textBaseline = "alphabetic"; x.fillText(name, 34 * s, 196 * s);
    x.font = `700 ${22 * s}px Inter, sans-serif`;
    let tx = 34 * s, ty = 230 * s;
    ["Salaires", "Débouchés", "Évolutions"].forEach((t, k) => { const w = x.measureText(t).width + 32 * s; if (tx + w > c.width - 30 * s) { tx = 34 * s; ty += 52 * s; } x.fillStyle = "#F3F1FF"; rr(x, tx, ty, w, 42 * s, 21 * s); x.fill(); x.fillStyle = "#5B4BDB"; x.fillText(t, tx + 16 * s, ty + 29 * s); tx += w + 10 * s; });
    x.fillStyle = "#E91E8C"; x.font = `700 ${20 * s}px Inter, sans-serif`; x.fillText("FICHE MÉTIER", 34 * s, (CH - 34) * s);
    cardTex[i].needsUpdate = true;
  }
  const car = new T.Group(); const carRefl = new T.Group();
  const planeGeo = new T.PlaneGeometry(CW, CH);
  const cardMats = [];
  JOBS.forEach((j, i) => {
    const c = document.createElement("canvas"); c.width = CW * 2; c.height = CH * 2;
    const tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace; tex.anisotropy = 4; cardTex.push(tex);
    const th = i / JOBS.length * Math.PI * 2;
    const mk = (parent, opacity, flip) => {
      const holder = new T.Group(); holder.position.set(Math.sin(th) * CR, 0, Math.cos(th) * CR); holder.rotation.y = th;
      const fm = new T.MeshBasicMaterial({ map: tex, transparent: true, opacity }); const bm = new T.MeshBasicMaterial({ map: backTex, transparent: true, opacity });
      const f = new T.Mesh(planeGeo, fm); const b = new T.Mesh(planeGeo, bm); b.rotation.y = Math.PI; holder.add(f, b); parent.add(holder);
      cardMats.push([fm, opacity], [bm, opacity]);
    };
    mk(car, 1); mk(carRefl, .16);
  });
  carRefl.scale.y = -1; carRefl.position.y = -(CH + 46);
  const carRoot = new T.Group(); carRoot.add(car, carRefl); carRoot.position.copy(P(540, 1000, -CR)); carRoot.rotation.x = .07;
  setLayer(carRoot, L_BACK); scene.add(carRoot);
  let fontsDrawn = false;
  function ensureCards() { const ok = document.fonts && document.fonts.check("900 40px Outfit"); if (!fontsDrawn || (ok && fontsDrawn === "fallback")) { JOBS.forEach((_, i) => drawCard(i)); fontsDrawn = ok ? true : "fallback"; } }

  // S6 : formes brillantes qui flottent autour des cartes
  const shapeDefs = [
    [new T.SphereGeometry(58, 40, 28), "#EC4899", 95, 505], [new T.TorusGeometry(54, 20, 24, 80), "#7C3AED", 985, 470],
    [new T.CapsuleGeometry(30, 70, 8, 24), "#00B4D8", 70, 1090], [new T.SphereGeometry(44, 40, 28), "#1DD1A1", 1010, 1110],
    [new T.TorusGeometry(46, 17, 24, 80), "#4F46E5", 990, 1520], [new T.SphereGeometry(66, 40, 28), "#E91E8C", 120, 1600],
    [new T.CapsuleGeometry(24, 60, 8, 24), "#2ED573", 560, 1700], [new T.SphereGeometry(30, 32, 24), "#00B4D8", 300, 470]];
  const shapes = shapeDefs.map(([geo, c, x, y], i) => { const m = new T.Mesh(geo, glossy(c)); m.userData = { home: P(x, y, -120 - (i % 3) * 80), ph: i * 1.3 }; setLayer(m, L_BACK); scene.add(m); return m; });

  // S7 : confettis 3D du « 100 % gratuit »
  const conf7 = makeConfetti(80, ["#FFFFFF", "#FFE45E", "#1DD1A1", "#FFFFFF", "#4F46E5", "#FDE68A"], 26);
  setLayer(conf7.mesh, L_FRONT); scene.add(conf7.mesh);

  // S9 : arbre de fin + anneau qui orbite
  const tree9 = makeTree(0.43); tree9.g.position.copy(P(540, 450)); setLayer(tree9.g, L_BACK); scene.add(tree9.g);
  const ring9 = makeGyro([175], ["#EC4899"], 5); ring9.g.position.copy(P(540, 440)); setLayer(ring9.g, L_SPLIT); scene.add(ring9.g);

  /* ======================= ÉTAT À L'INSTANT t ======================= */
  const cb = document.getElementById("c3b"), cf = document.getElementById("c3f");
  function update(t) {
    // --- S1 arbre ---
    const s1 = t < 2.12;
    tree1.g.visible = s1;
    if (s1) {
      const gs = [eio(rp(t, .05, .55))].concat([1, 2, 3, 4].map(i => eio(rp(t, .28 + i * .12, .66 + i * .12))));
      const leafS = [0, 1, 2, 3].map(i => back(rp(t, .62 + i * .1, 1.04 + i * .1), 3.5) * (1 + .14 * Math.sin(Math.PI * rp(t, 1.1 + i * .08, 1.6 + i * .08))));
      if (t >= 1.72) leafS[1] = 0;
      const exit = ei3(rp(t, 1.76, 2.08));
      growTree(tree1, gs, back(rp(t, 0, .45), 3), leafS, 1 - exit);
      tree1.g.scale.setScalar(lerp(.82, 1.04, eo3(rp(t, 0, 1.75))) * (1 + .35 * exit));
      tree1.g.rotation.set(.12, -.75 + .95 * eo3(rp(t, 0, 1.9)), lerp(-.08, .04, sio(rp(t, 0, 2))));
      tree1.g.position.copy(P(540, 726 + 60 * (1 - eo3(rp(t, 0, 1.2))) - 120 * exit));
    }
    rib1.visible = t > .12 && t < 2.0;
    if (rib1.visible) {
      showRibbon(rib1a, ei3(rp(t, 1.5, 1.95)), eo3(rp(t, .15, 1.15)));
      showRibbon(rib1b, ei3(rp(t, 1.55, 1.98)), eo3(rp(t, .3, 1.25)));
      rib1.rotation.set(.18, t * 1.5, .32);
    }
    conf1.mesh.visible = t > .95 && t < 2.05;
    if (conf1.mesh.visible) placeConfetti(conf1, P(540, 640), rp(t, .95, 2.05), rp(t, 1.7, 2.05), 260);
    // --- feuille -> plein écran ---
    fly.visible = t >= 1.72 && t < 2.12;
    if (fly.visible) {
      const x = ei3(rp(t, 1.72, 2.06));
      fly.position.copy(flyFrom).lerp(P(540, 960, 200), x);
      fly.scale.setScalar(lerp(1.04, 28, x));
      flyMat.emissiveIntensity = x; flyMat.color.set("#1DD1A1").lerp(new T.Color(0, 0, 0), x); flyMat.envMapIntensity = 1 - x; flyMat.clearcoat = .8 * (1 - x);
    }
    // --- S2 anneaux autour de Cléo ---
    gyro2.g.visible = t > 2.3 && t < 3.62;
    if (gyro2.g.visible) {
      const s = back(rp(t, 2.3, 2.75), 1.8) * (1 - ei3(rp(t, 3.42, 3.62)));
      gyro2.g.scale.setScalar(Math.max(1e-3, s));
      gyro2.rings[0].rotation.set(1.25 + t * .5, t * .9, 0); gyro2.rings[1].rotation.set(1.9 - t * .6, -t * .7, .4);
    }
    // --- S3 téléphone : rubans + anneaux ---
    rib3.visible = t > 3.62 && t < 5.5;
    if (rib3.visible) {
      showRibbon(rib3a, ei3(rp(t, 5.15, 5.45)), eo3(rp(t, 3.65, 4.3)));
      showRibbon(rib3b, ei3(rp(t, 5.18, 5.48)), eo3(rp(t, 3.75, 4.4)));
      showRibbon(rib3c, ei3(rp(t, 5.12, 5.42)), eo3(rp(t, 3.85, 4.5)));
      rib3.rotation.set(.1, t * 1.25, .22); rib3.scale.setScalar(1 + .25 * ei3(rp(t, 5.2, 5.5)));
    }
    pulse3.visible = t > 3.8 && t < 5.42;
    if (pulse3.visible) pulseRings.forEach((m, k) => { const ph = (((t - 3.8) / .9 + k / 3) % 1 + 1) % 1; m.scale.setScalar(.7 + ph * 1.1); m.material.opacity = (1 - ph) * .9 * rp(t, 3.8, 4.0) * (1 - rp(t, 5.2, 5.42)); m.rotation.set(.35, -.25, 0); });
    // --- tunnel ---
    tunnel.visible = t > 5.3 && t < 6.02;
    if (tunnel.visible) {
      const x = rp(t, 5.3, 6.0);
      tunnel.position.z = -600 + x * 5200;
      tunRings.forEach((m, i) => { m.rotation.z = i * .5 + t * 2; m.material.opacity = cl(x * 6) * (1 - rp(t, 5.82, 6.0)); });
    }
    // --- S4 gyroscope + particules ---
    gyro4.g.visible = t > 5.62 && t < 7.33;
    if (gyro4.g.visible) {
      const ex = ei3(rp(t, 7.08, 7.32));
      gyro4.g.scale.setScalar(Math.max(1e-3, back(rp(t, 5.65, 6.15), 1.6) * (1 + 1.6 * ex)));
      gyro4.rings.forEach((m, k) => { m.rotation.set(1.15 + .35 * k + t * .8 * (k % 2 ? 1 : -1), t * (.6 + .3 * k), k * .5); m.material.opacity = 1 - ex; });
    }
    pts.visible = t > 5.6 && t < 7.35;
    if (pts.visible) {
      for (let i = 0; i < NP; i++) { const b = pbase[i]; let y = b.y + (t - 5.6) * b.v; ppos[i * 3] = b.x; ppos[i * 3 + 1] = y; ppos[i * 3 + 2] = b.z; }
      pgeo.attributes.position.needsUpdate = true; pts.material.opacity = rp(t, 5.65, 5.95) * (1 - rp(t, 7.1, 7.33)); pts.rotation.y = (t - 5.6) * .25;
    }
    // --- S5 carrousel ---
    carRoot.visible = t > 7.36 && t < 9.36;
    let blurB = 0;
    if (carRoot.visible) {
      ensureCards();
      const r = back(rp(t, 7.38, 7.93), 1.4);
      const a = t < 9.0 ? lerp(-1.2, Math.PI * 1.1, sio(rp(t, 7.38, 8.98))) : Math.PI * 1.1 + Math.PI * 1.6 * ei3(rp(t, 9.0, 9.32));
      car.rotation.y = -a; carRefl.rotation.y = -a;
      carRoot.scale.setScalar(Math.max(1e-3, .4 + .6 * r));
      const op = cl(r) * (1 - rp(t, 9.2, 9.34));
      cardMats.forEach(([m, o]) => { m.opacity = o * op; });
      blurB = 9 * ei3(rp(t, 9.0, 9.3));
    }
    // --- S6 formes flottantes ---
    const s6 = t > 9.28 && t < 11.12;
    shapes.forEach((m, i) => {
      m.visible = s6; if (!s6) return;
      const inn = back(rp(t, 9.3 + i * .05, 9.72 + i * .05), 2.2), ex = ei3(rp(t, 10.85, 11.1));
      m.position.copy(m.userData.home).lerp(P(540, 900, -200), ex); m.position.y += 22 * Math.sin((t - 9.3) * 3 + m.userData.ph);
      m.rotation.set(t * .9 + i, t * 1.1 + i * .5, i * .3);
      m.scale.setScalar(Math.max(1e-3, inn * (1 - ex)));
    });
    // --- S7 confettis 3D ---
    conf7.mesh.visible = t > 11.88 && t < 13.3;
    if (conf7.mesh.visible) placeConfetti(conf7, P(540, 760, 150), rp(t, 11.88, 13.3), rp(t, 12.95, 13.28), 520);
    // --- S9 arbre de fin ---
    tree9.g.visible = t > 14.95; ring9.g.visible = t > 15.3;
    if (tree9.g.visible) {
      const gs = [eio(rp(t, 15.0, 15.32))].concat([1, 2, 3, 4].map(i => eio(rp(t, 15.12 + i * .06, 15.37 + i * .06))));
      const leafS = [0, 1, 2, 3].map(i => back(rp(t, 15.3 + i * .06, 15.6 + i * .06), 3.5));
      growTree(tree9, gs, back(rp(t, 14.98, 15.28), 3), leafS, 1);
      tree9.g.rotation.set(.1, -.6 + .6 * eo3(rp(t, 14.95, 15.9)) + .14 * Math.sin(Math.max(0, t - 15.0) * 2.2), 0);
    }
    if (ring9.g.visible) { ring9.g.scale.setScalar(Math.max(1e-3, back(rp(t, 15.3, 15.75), 2))); ring9.rings[0].rotation.set(1.2 + .2 * Math.sin(t * 2), t * 1.4, .3); }

    // flou de mouvement des canevas sur les passages rapides
    cb.style.filter = blurB > .05 ? `blur(${blurB.toFixed(2)}px)` : "none";
    const blurF = t > 5.3 && t < 6.0 ? 2.5 * Math.sin(Math.PI * rp(t, 5.3, 6.0)) : 0;
    cf.style.filter = blurF > .05 ? `blur(${blurF.toFixed(2)}px)` : "none";
  }

  update(1.7199); tree1.g.updateMatrixWorld(true); flyFrom = tree1.leaves[1].getWorldPosition(new T.Vector3());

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
