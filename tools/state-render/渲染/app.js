/* 实物状态仿真渲染：只读 IR（ir-data.js），按用户所选工艺换材质/颜色；LED 亮度由 ngspice 频率/导通占比驱动（展示层） */
(function () {
  const IR = window.PHYSICAL_STATE_IR;
  if (!IR) { document.body.innerHTML = '<pre>缺少 ir-data.js：先运行 build_ir.py</pre>'; return; }
  const G = IR.原始对象.gerber;
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  const gkoEntry = Object.entries(G).find(([n]) => n.toUpperCase().endsWith('.GKO')) || Object.entries(G)[0];
  const bbox = gkoEntry[1].bbox;
  const [xmin, ymin, xmax, ymax] = bbox;
  const W = xmax - xmin, H = ymax - ymin, cx = (xmin + xmax) / 2, cy = (ymin + ymax) / 2;

  const view = document.getElementById('view');
  const renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(view.clientWidth, view.clientHeight);
  view.appendChild(renderer.domElement);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0f1216);
  const camera = new THREE.PerspectiveCamera(38, view.clientWidth / view.clientHeight, 0.1, 2000);
  camera.position.set(0, -H * 0.35, Math.max(W, H) * 1.55);
  camera.lookAt(0, 0, 0);
  scene.add(new THREE.AmbientLight(0xffffff, 1.25));
  const dl = new THREE.DirectionalLight(0xffffff, 1.6);
  dl.position.set(40, -60, 120);
  scene.add(dl);

  const gx = (x) => x - cx, gy = (y) => y - cy;
  const boardMat = new THREE.MeshStandardMaterial({ color: 0x2f6b3f, roughness: 0.55, metalness: 0.0 });
  const board = new THREE.Mesh(new THREE.PlaneGeometry(W, H), boardMat);
  board.position.z = 0;
  scene.add(board);

  const layerGroups = {};
  function addLines(layerName, color, z, opacity) {
    const segs = G[layerName] ? G[layerName].segments : [];
    if (!segs.length) return null;
    const pos = new Float32Array(segs.length * 6);
    segs.forEach((s, i) => {
      pos[i * 6] = gx(s[0]); pos[i * 6 + 1] = gy(s[1]); pos[i * 6 + 2] = z;
      pos[i * 6 + 3] = gx(s[2]); pos[i * 6 + 4] = gy(s[3]); pos[i * 6 + 5] = z;
    });
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.LineBasicMaterial({ color, transparent: opacity < 1, opacity });
    const line = new THREE.LineSegments(geo, mat);
    line.userData.baseColor = color;
    scene.add(line);
    layerGroups[layerName] = line;
    return line;
  }
  function addPads(layerName, color, z, size) {
    const fl = G[layerName] ? G[layerName].flashes : [];
    if (!fl.length) return null;
    const pos = new Float32Array(fl.length * 3);
    fl.forEach((f, i) => { pos[i * 3] = gx(f.x); pos[i * 3 + 1] = gy(f.y); pos[i * 3 + 2] = z; });
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const mat = new THREE.PointsMaterial({ color, size, sizeAttenuation: true, transparent: true, opacity: 0.95 });
    const pts = new THREE.Points(geo, mat);
    scene.add(pts);
    return pts;
  }

  // 层：GKO 板框、GTL/GBL 铜、GTO/GBO 丝印（键名按样本实际文件后缀匹配）
  const pick = (ext) => Object.keys(G).find((n) => n.toUpperCase().endsWith(ext));
  const outline = addLines(pick('.GKO'), 0xffd166, 1.6, 1);
  const topCu = addLines(pick('.GTL'), 0xb87333, 0.9, 0.95);
  const botCu = addLines(pick('.GBL'), 0x8a5a2b, -0.9, 0.75);
  const topSilk = addLines(pick('.GTO'), 0xf2f2f2, 1.3, 0.95);
  const botSilk = addLines(pick('.GBO'), 0xf2f2f2, -1.3, 0.5);
  const topPads = addPads(pick('.GTL'), 0xd4af37, 1.0, 1.6);
  const botPads = addPads(pick('.GBL'), 0xc0c0c0, -1.0, 1.6);

  // LED 指示（展示层）：位置放板右上角
  const ledMat = new THREE.MeshStandardMaterial({ color: 0x33ff88, emissive: 0x33ff88, emissiveIntensity: 0.2 });
  const led = new THREE.Mesh(new THREE.SphereGeometry(2.4, 24, 16), ledMat);
  led.position.set(W / 2 - 9, H / 2 - 8, 4);
  scene.add(led);

  // 工艺选择
  const mat = IR.材料库, opts = IR.材料库.process_options, base = IR.材料槽.工艺;
  function fill(id, values, selected) {
    const el = document.getElementById(id);
    el.innerHTML = '';
    values.forEach((v) => {
      const o = document.createElement('option');
      o.value = String(v); o.textContent = String(v);
      if (String(v) === String(selected)) o.selected = true;
      el.appendChild(o);
    });
    return el;
  }
  const selBase = fill('base', opts.base_material, base.base_material);
  const selMask = fill('mask', opts.solder_mask_color, base.solder_mask_color);
  const selFinish = fill('finish', opts.surface_finish, base.surface_finish);
  const selSilk = fill('silk', opts.silkscreen_color, base.silkscreen_color);
  const selOz = fill('oz', opts.copper_thickness_oz, base.copper_thickness_oz);

  const hex = (h) => parseInt(String(h).replace('#', ''), 16);
  function applyProcess() {
    const bm = mat.base_materials[selBase.value];
    const mc = mat.solder_mask.colors[selMask.value].base_color;
    const fin = mat.surface_finish[selFinish.value];
    const silk = mat.silkscreen.colors[selSilk.value].base_color;
    const oz = Number(selOz.value);
    boardMat.color.setHex(hex(mc));
    boardMat.roughness = mat.solder_mask.roughness;
    boardMat.metalness = selBase.value === 'Al-substrate' ? 0.8 : 0.0;
    if (topPads) topPads.material.color.setHex(hex(fin.appearance.base_color));
    if (botPads) botPads.material.color.setHex(hex(fin.appearance.base_color));
    if (topSilk) topSilk.material.color.setHex(hex(silk));
    if (botSilk) botSilk.material.color.setHex(hex(silk));
    const tUm = oz * mat.copper.oz_to_um;
    const rho = mat.copper.resistivity_ohm_m_20c;
    const rsq = rho / (tUm * 1e-6);
    document.getElementById('dkdf').textContent = bm.dk + ' / ' + bm.df;
    document.getElementById('tg').textContent = bm.tg_c + ' °C / ' + bm.thermal_conductivity_w_mk + ' W/mK';
    document.getElementById('cu').textContent = tUm + ' µm / ' + (rsq * 1000).toFixed(3) + ' mΩ/sq';
    document.getElementById('fin').textContent = fin.contact_resistance_mohm + ' mΩ（' + fin.name + '）';
  }
  [selBase, selMask, selFinish, selSilk, selOz].forEach((el) => el.addEventListener('change', applyProcess));
  applyProcess();

  // 文本区
  const L = IR.拉普拉斯线性段;
  document.getElementById('hs').textContent = (L.H_s_数值 || L.H_s) + '  （符号：' + L.H_s + '）';
  document.getElementById('pole').textContent = L.极点;
  document.getElementById('step').textContent = L.阶跃响应_数值 || L.阶跃响应;
  const r42 = IR.仿真结果.find((r) => Math.abs(r.vcc - 4.2) < 1e-9) || IR.仿真结果[0];
  const n = r42.ngspice;
  document.getElementById('freq').textContent = n.freq_hz + ' Hz / ' + n.period_s + ' s';
  document.getElementById('led').textContent = n.led_i_avg_mA + ' / ' + n.led_i_max_mA + ' mA';
  document.getElementById('conduct').textContent = n.led_conduct_pct + '%';
  document.getElementById('outv').textContent = n.out_high_v + ' / ' + n.out_low_v + ' V';
  const tbl = document.getElementById('cmp');
  tbl.innerHTML = '<tr><th>指标</th><th>ngspice 4.2V</th><th>行为级 4.2V</th><th>ngspice 5V</th><th>行为级 5V</th></tr>' +
    [['频率 Hz', 'freq_hz'], ['LED 平均 mA', 'led_i_avg_mA'], ['LED 最大 mA', 'led_i_max_mA'], ['导通 %', 'led_conduct_pct']]
      .map(([label, key]) => {
        const a = IR.仿真结果[0], b = IR.仿真结果[1];
        return `<tr><td>${label}</td><td>${a.ngspice[key]}</td><td>${a['行为级'][key]}</td><td>${b.ngspice[key]}</td><td>${b['行为级'][key]}</td></tr>`;
      }).join('');

  // 波形图：读 IR.波形（ngspice CSV 抽稀），电压/电流同图不同量程
  const waveSel = document.getElementById('wvcc');
  function drawWave() {
    const cv = document.getElementById('wave'), ctx = cv.getContext('2d');
    const w = IR.波形[waveSel.value], vcc = Number(waveSel.value);
    ctx.clearRect(0, 0, cv.width, cv.height);
    ctx.strokeStyle = '#2a313c'; ctx.beginPath();
    for (let i = 1; i < 4; i++) { ctx.moveTo(0, cv.height * i / 4); ctx.lineTo(cv.width, cv.height * i / 4); }
    ctx.stroke();
    const idx = w.t.map((t, i) => t >= 6 ? i : -1).filter((i) => i >= 0);
    const t0 = w.t[idx[0]], t1 = w.t[idx[idx.length - 1]];
    const imax = Math.max(...idx.map((i) => w.led_mA[i]), 1);
    const X = (t) => 4 + (t - t0) / (t1 - t0) * (cv.width - 8);
    const Yv = (v) => cv.height - 6 - (v / vcc) * (cv.height - 12);
    const Yi = (i) => cv.height - 6 - (i / imax) * (cv.height - 12);
    const stroke = (arr, color, Y) => {
      ctx.strokeStyle = color; ctx.lineWidth = 1.2; ctx.beginPath();
      idx.forEach((i, k) => { const x = X(w.t[i]), y = Y(arr[i]); k ? ctx.lineTo(x, y) : ctx.moveTo(x, y); });
      ctx.stroke();
    };
    stroke(w.out_v, '#ffd166', (v) => Yv(v));
    stroke(w.base_v, '#9ad1ff', (v) => Yv(v));
    stroke(w.led_mA, '#5fe08a', Yi);
  }
  waveSel.addEventListener('change', drawWave);
  drawWave();

  window.addEventListener('resize', () => {
    renderer.setSize(view.clientWidth, view.clientHeight);
    camera.aspect = view.clientWidth / view.clientHeight;
    camera.updateProjectionMatrix();
  });

  // LED 脉动：用 ngspice 的 4.2V 频率与占空比（展示层）
  const freq = n.freq_hz, duty = n.duty_out;
  const ledfill = document.getElementById('ledfill');
  let t0 = performance.now();
  function animate() {
    const t = (performance.now() - t0) / 1000;
    const phase = (t * freq) % 1;
    const on = phase < duty ? 1 : 0;
    // 加一点呼吸般的渐变使观感接近 555 积分后的三角波
    const tri = phase < duty ? phase / duty : 1 - (phase - duty) / (1 - duty);
    ledMat.emissiveIntensity = 0.15 + 1.4 * Math.min(1, tri * 1.2);
    ledfill.style.width = (Math.min(1, tri * 1.2) * 100).toFixed(1) + '%';
    renderer.render(scene, camera);
    requestAnimationFrame(animate);
  }
  animate();
})();
