(function () {
  'use strict';

  var D = JSON.parse(document.getElementById('demo-data').textContent);
  var NS = 'http://www.w3.org/2000/svg';
  var SUP = {'-':'⁻','+':'⁺','0':'⁰','1':'¹','2':'²','3':'³','4':'⁴','5':'⁵','6':'⁶','7':'⁷','8':'⁸','9':'⁹'};
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(s) { return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); }
  function sup(v) { return String(v).split('').map(function (c) { return SUP[c] || c; }).join(''); }
  function sci(v, d) {
    if (v === 0) return '0';
    var a = Math.abs(v).toExponential(d === undefined ? 3 : d).split('e');
    return (v < 0 ? '−' : '') + a[0] + '×10' + sup(Number(a[1]));
  }
  function sciSigned(v, d) { return (v > 0 ? '+' : '') + sci(v, d); }
  function signedPct(v) {
    var s = (v * 100).toFixed(2).replace('-', '−');
    return (v > 0 ? '+' : '') + s + '%';
  }
  function pctUnsigned(v) { return (v * 100).toFixed(2) + '%'; }
  function fmtHval(v) {
    var a = Math.abs(v);
    if (a === 0) return '0';
    if (a >= 100) return (v < 0 ? '−' : '') + a.toFixed(1);
    if (a >= 1) return (v < 0 ? '−' : '') + a.toFixed(2);
    if (a >= 0.01) return (v < 0 ? '−' : '') + a.toFixed(3);
    return sci(v, 1);
  }
  function fmtCell(v) {
    var a = Math.abs(v);
    if (a < 1e-10) return '≈0';
    if (a >= 0.01) return (v < 0 ? '−' : '') + a.toFixed(4);
    return sci(v, 1);
  }
  function pad2(n) { return n < 10 ? '0' + n : String(n); }

  // ---------- hero orbit ----------
  function initHero() {
    var g = $('#heroOrbit');
    if (!g) return;
    D.plates.forEach(function (p, i) {
      var angle = -90 + i * 20;
      var rad = angle * Math.PI / 180;
      var x = Math.cos(rad) * 213;
      var y = Math.sin(rad) * 213;
      var rect = document.createElementNS(NS, 'rect');
      rect.setAttribute('x', '-12'); rect.setAttribute('y', '-4.5');
      rect.setAttribute('width', '24'); rect.setAttribute('height', '9'); rect.setAttribute('rx', '2.2');
      rect.setAttribute('transform', 'translate(' + x.toFixed(1) + ' ' + y.toFixed(1) + ') rotate(' + (angle + 90).toFixed(1) + ')');
      rect.setAttribute('fill', p.kind === 'inject' ? '#6ad4a5' : '#67b7e8');
      rect.setAttribute('fill-opacity', '0.86');
      rect.setAttribute('stroke', '#d8fff8'); rect.setAttribute('stroke-opacity', '0.38'); rect.setAttribute('stroke-width', '0.8');
      g.appendChild(rect);
    });
  }

  // ---------- 19 x 19 capacitance matrix ----------
  function initMatrix() {
    var grid = $('#matrixGrid');
    if (!grid) return;
    var labels = [];
    for (var a = 1; a <= 18; a++) labels.push(String(a));
    labels.push('TM');
    var maxAbs = Math.max.apply(null, D.matrix.flat().map(Math.abs));
    function bgOf(v) {
      var av = Math.abs(v);
      if (av < 1e-9) return '#f4f8fc';
      var t = (Math.log10(av) + 9) / (Math.log10(maxAbs) + 9);
      t = Math.max(0, Math.min(1, t));
      var alpha = (0.10 + 0.82 * Math.pow(t, 0.85)).toFixed(3);
      return v >= 0 ? 'rgba(10,155,138,' + alpha + ')' : 'rgba(223,108,79,' + alpha + ')';
    }
    function setCell(i, j, node) {
      var v = D.matrix[i][j];
      var av = Math.abs(v);
      $$('.mcell.selected', grid).forEach(function (c) { c.classList.remove('selected'); });
      if (node) node.classList.add('selected');
      $('#mxCellCode').textContent = 'C[' + (i + 1) + ',' + (j + 1) + ']';
      $('#mxCellValue').innerHTML = fmtCell(v) + '<small>pF</small>';
      var kind, note;
      if (i === 18 && j === 18) {
        kind = 'TM 自电容';
        note = '检验质量的对地自电容。所有与 TM 相关的互电容都可以在最后一行 / 列直接读到。';
      } else if (i === j) {
        kind = (i < 18 ? D.plates[i].name : 'TM') + ' 的自电容';
        note = '该极板对地及对其他导体的总电容（麦克斯韦矩阵对角元 Cᵢᵢ = cᵢ₀ + Σⱼ≠ᵢ cᵢⱼ）；注意该行所有矩阵元之和等于极板对地电容 cᵢ₀，而非自电容 Cᵢᵢ。';
      } else if (i === 18 || j === 18) {
        var p = D.plates[i === 18 ? j : i];
        kind = 'TM ↔ ' + p.short + ' 互电容';
        note = '|C| = ' + av.toFixed(4) + ' pF。非对角元为负的麦克斯韦电容；真正用于能量公式的是矩阵元本身。';
      } else if (av < 1e-9) {
        kind = '极板 ' + (i + 1) + ' ↔ 极板 ' + (j + 1) + ' · 近零项';
        note = '接近 0，主要来自数值残差或很弱的边缘耦合。热图里这些格子保持浅色。';
      } else {
        kind = '极板 ' + (i + 1) + ' ↔ 极板 ' + (j + 1) + ' 互电容';
        note = '极板之间的直接互电容；数值通常远小于对角元和 TM 行 / 列。';
      }
      $('#mxCellKind').textContent = kind;
      $('#mxCellNote').textContent = note;
    }
    grid.innerHTML = '';
    var corner = document.createElement('div');
    corner.className = 'mx-corner'; corner.innerHTML = 'i↓<br>j→';
    grid.appendChild(corner);
    labels.forEach(function (l, j) {
      var h = document.createElement('div'); h.className = 'mx-axis' + (j === 18 ? ' tm' : '');
      h.textContent = l; grid.appendChild(h);
    });
    for (var i = 0; i < 19; i++) {
      var rh = document.createElement('div'); rh.className = 'mx-axis' + (i === 18 ? ' tm' : '');
      rh.textContent = labels[i]; grid.appendChild(rh);
      for (var j = 0; j < 19; j++) {
        var v = D.matrix[i][j];
        var b = document.createElement('button');
        b.type = 'button'; b.className = 'mcell'; b.dataset.i = i; b.dataset.j = j;
        b.style.background = bgOf(v);
        b.setAttribute('aria-label', 'C ' + (i + 1) + ',' + (j + 1) + ' = ' + fmtCell(v) + ' pF');
        b.title = 'C[' + (i + 1) + ',' + (j + 1) + '] = ' + fmtCell(v) + ' pF';
        grid.appendChild(b);
      }
    }
    grid.addEventListener('pointerover', function (ev) {
      var c = ev.target.closest ? ev.target.closest('.mcell') : null;
      if (c) setCell(Number(c.dataset.i), Number(c.dataset.j), c);
    });
    grid.addEventListener('focusin', function (ev) {
      var c = ev.target.closest ? ev.target.closest('.mcell') : null;
      if (c) setCell(Number(c.dataset.i), Number(c.dataset.j), c);
    });
    var initial = grid.querySelector('.mcell[data-i="18"][data-j="18"]');
    if (initial) setCell(18, 18, initial);
    var gmax = Math.max.apply(null, D.groups.map(function (g) { return g.max; }));
    var gh = D.groups.map(function (g) {
      var range = (g.max - g.min) < 0.0005 ? g.min.toFixed(3) : g.min.toFixed(3) + '–' + g.max.toFixed(3);
      var width = Math.max(4, g.max / gmax * 100);
      return '<div class="group-row"><span class="gname">' + esc(g.name) + '</span><span class="gbar"><i style="width:' + width.toFixed(1) + '%"></i></span><span class="gvalue">' + range + ' pF</span></div>';
    }).join('');
    $('#mxGroups').innerHTML = gh;
  }

  // ---------- stiffness cards and old/new log plots ----------
  function drawLogChart(containerId, rows) {
    var el = document.getElementById(containerId);
    if (!el) return;
    var vals = [];
    rows.forEach(function (r) { vals.push(Math.abs(r.old), Math.abs(r.fit)); });
    var lo = Math.floor(Math.log10(Math.min.apply(null, vals)));
    var hi = Math.ceil(Math.log10(Math.max.apply(null, vals)));
    var span = hi - lo;
    var ticks = [];
    for (var e = lo; e <= hi; e++) ticks.push(e);
    function pos(v) { return (Math.log10(Math.abs(v)) - lo) / span * 100; }
    function tickHtml() {
      return ticks.map(function (e) { return '<span class="log-tick" style="left:' + ((e - lo) / span * 100).toFixed(2) + '%">10' + sup(e) + '</span>'; }).join('');
    }
    var html = rows.map(function (r) {
      var a = Math.min(pos(r.old), pos(r.fit));
      var w = Math.abs(pos(r.old) - pos(r.fit));
      return '<div class="log-row"><div class="log-sym">' + esc(r.symbol) + '</div><div>' +
        '<div class="log-track">' + tickHtml() +
        '<span class="log-connect" style="left:' + a.toFixed(2) + '%;width:' + w.toFixed(2) + '%"></span>' +
        '<span class="log-marker old" style="left:' + pos(r.old).toFixed(2) + '%" title="旧重划网格：' + sciSigned(r.old, 3) + ' ' + esc(r.unit) + '"></span>' +
        '<span class="log-marker new" style="left:' + pos(r.fit).toFixed(2) + '%" title="固定网格拟合：' + sciSigned(r.fit, 3) + ' ' + esc(r.unit) + '"></span>' +
        '</div>' +
        '<div class="log-caption">' +
          '<span class="' + (r.old > 0 ? 'is-pos' : '') + '"><i class="dot old"></i>旧 <b>' + sciSigned(r.old, 3) + '</b></span>' +
          '<span><i class="dot new"></i>新 <b>' + sciSigned(r.fit, 3) + '</b></span>' +
        '</div></div></div>';
    }).join('');
    el.innerHTML = html;
    el.setAttribute('role', 'img');
    el.setAttribute('aria-label', '旧重划网格与固定网格拟合的刚度绝对值对数对比；' + rows.map(function (r) { return r.symbol + ' 旧 ' + sciSigned(r.old, 3) + '，新 ' + sciSigned(r.fit, 3); }).join('；'));
  }

  function initStiffness() {
    var cards = $('#stiffCards');
    if (!cards) return;
    cards.innerHTML = D.stiffness.map(function (r) {
      return '<article class="card kcard"><div class="kcard-top"><div><div class="k-symbol">' + esc(r.symbol) + '</div></div><div class="k-name">' + esc(r.name) + '</div></div>' +
        '<div class="k-value">' + sci(r.fit, 3) + '</div>' +
        '<div class="k-unit">' + esc(r.unit) + ' · 1 V 注入</div>' +
        '<span class="k-pill">小步长散布 ' + r.spread.toFixed(2) + '%</span></article>';
    }).join('');
    drawLogChart('chartTrans', D.stiffness.filter(function (r) { return !r.isRot; }));
    drawLogChart('chartRot', D.stiffness.filter(function (r) { return r.isRot; }));
    var posOld = D.stiffness.filter(function (r) { return r.old > 0; }).map(function (r) { return r.symbol; });
    var x = D.stiffness.find(function (r) { return r.id === 'x'; });
    var y = D.stiffness.find(function (r) { return r.id === 'y'; });
    var z = D.stiffness.find(function (r) { return r.id === 'z'; });
    var ratioX = Math.abs(x.fit / x.analytic).toFixed(1);
    var lowY = Math.round((1 - Math.abs(y.fit / y.analytic)) * 100);
    var lowZ = Math.round((1 - Math.abs(z.fit / z.analytic)) * 100);
    var html = '<strong>修正不只是“数值大小”：</strong> 旧法有 ' + posOld.length + ' 项为正（' + posOld.join('、') + '），与静电软化矛盾；固定网格新法 ' + D.stiffness.length + ' 项全负。' +
      '旧平行板简化式只把各面的 c<sub>iT</sub>/g<sub>i</sub>² 相加：x 的完整场值约为它的 ' + ratioX + ' 倍，y、z 分别约低 ' + lowY + '%、' + lowZ + '%，只能当量级校核。';
    $('#stiffInsight').innerHTML = html;
  }

  // ---------- amplitude convergence chart ----------
  var stepDof = null;
  function tickDigits(step) {
    var a = Math.abs(step);
    if (a >= 1) return 0;
    if (a >= 0.1) return 1;
    if (a >= 0.01) return 2;
    if (a >= 0.001) return 3;
    return 4;
  }
  function niceStep(raw) {
    var p = Math.pow(10, Math.floor(Math.log10(raw)));
    var n = raw / p;
    var m = n <= 1 ? 1 : n <= 2 ? 2 : n <= 5 ? 5 : 10;
    return m * p;
  }
  function renderStep(id) {
    stepDof = id;
    var r = D.stiffness.find(function (x) { return x.id === id; });
    if (!r) return;
    $$('#stepTabs button').forEach(function (b) {
      var on = b.dataset.dof === id; b.classList.toggle('active', on); b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    var steps = r.steps;
    var vals = steps.map(function (s) { return s.devPct; });
    var lo = Math.min.apply(null, [0].concat(vals));
    var hi = Math.max.apply(null, [0].concat(vals));
    if (hi - lo < 0.08) { lo = -0.1; hi = 0.1; }
    var pad = Math.max((hi - lo) * 0.09, 0.015);
    lo -= pad; hi += pad;
    var step = niceStep((hi - lo) / 4);
    var yMin = Math.floor(lo / step) * step;
    var yMax = Math.ceil(hi / step) * step;
    if (yMin === yMax) yMax = yMin + step;
    var ticks = [];
    for (var tv = yMin; tv <= yMax + step * 0.002; tv += step) ticks.push(Number(tv.toFixed(8)));
    var W = 760, H = 306, L = 66, R = 55, T = 25, B = 48;
    var pw = W - L - R, ph = H - T - B;
    function X(i) { return L + (steps.length === 1 ? pw / 2 : i * pw / (steps.length - 1)); }
    function Y(v) { return T + (yMax - v) / (yMax - yMin) * ph; }
    var dig = tickDigits(step);
    var grid = ticks.map(function (t) {
      var yy = Y(t);
      return '<line x1="' + L + '" y1="' + yy.toFixed(2) + '" x2="' + (W - R) + '" y2="' + yy.toFixed(2) + '" stroke="#e2ebf3" stroke-width="1"/>' +
        '<text x="' + (L - 10) + '" y="' + (yy + 4).toFixed(2) + '" text-anchor="end" font-size="11" font-family="Cascadia Mono,Consolas,monospace" fill="#71859a">' + t.toFixed(dig).replace('-', '−') + '%</text>';
    }).join('');
    var pts = steps.map(function (s, i) { return X(i).toFixed(2) + ',' + Y(s.devPct).toFixed(2); }).join(' ');
    var dots = steps.map(function (s, i) {
      var cx = X(i), cy = Y(s.devPct);
      var desc = r.symbol + ' ' + s.ampLabel + '：k=' + sci(s.k, 3) + ' ' + r.unit + '，偏差 ' + (s.devPct >= 0 ? '+' : '') + s.devPct.toFixed(3) + '%';
      return '<circle cx="' + cx.toFixed(2) + '" cy="' + cy.toFixed(2) + '" r="' + (s.excluded ? '6' : '5.2') + '" fill="' + (s.excluded ? '#fff' : '#0a9b8a') + '" stroke="' + (s.excluded ? '#df6c4f' : '#fff') + '" stroke-width="' + (s.excluded ? '2.4' : '1.8') + '"><title>' + esc(desc) + '</title></circle>' +
        '<text x="' + cx.toFixed(2) + '" y="' + (H - 18) + '" text-anchor="middle" font-size="12" font-family="Cascadia Mono,Consolas,monospace" fill="#5b6e84">' + esc(s.ampLabel) + '</text>';
    }).join('');
    var xmark = steps.some(function (s) { return s.excluded; }) ? '<text x="' + (W - R - 4) + '" y="' + (Y(steps[steps.length - 1].devPct) - 14).toFixed(2) + '" text-anchor="end" font-size="11" fill="#ad5b3f">不参与拟合</text>' : '';
    var aria = r.symbol + ' 刚度的逐步长收敛图：' + steps.map(function (s) { return s.ampLabel + '，偏差 ' + s.devPct.toFixed(3) + '%'; }).join('；');
    var svg = '<svg class="conv-svg" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(aria) + '">' +
      '<line x1="' + L + '" y1="' + Y(0).toFixed(2) + '" x2="' + (W - R) + '" y2="' + Y(0).toFixed(2) + '" stroke="#8ccfbe" stroke-width="1.5" stroke-dasharray="4 5"/>' +
      grid +
      '<polyline fill="none" stroke="#0a9b8a" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round" points="' + pts + '"/>' + dots + xmark + '</svg>';
    $('#convChart').innerHTML = svg;
    $('#stepSpread').textContent = '小步长散布 ' + r.spread.toFixed(2) + '%';
    $('#stepDofLabel').textContent = r.symbol + ' · ' + r.name;
    $('#stepFit').textContent = '推荐 k_fit = ' + sci(r.fit, 3) + ' ' + r.unit + '（小步长对 a² 线性外推）';
    var chips = steps.map(function (s) {
      return '<span class="step-value' + (s.excluded ? ' excluded' : '') + '" title="' + esc(s.ampLabel) + '：k = ' + sci(s.k, 3) + ' ' + esc(r.unit) + '，相对推荐值 ' + (s.devPct >= 0 ? '+' : '') + s.devPct.toFixed(3) + '%">' + esc(s.ampLabel) + ' → ' + sci(s.k, 3) + (s.excluded ? ' *' : '') + '</span>';
    }).join('');
    $('#stepValues').innerHTML = chips;
    var inc = steps.filter(function (s) { return !s.excluded; });
    var ex = steps.filter(function (s) { return s.excluded; });
    var maxDev = Math.max.apply(null, inc.map(function (s) { return Math.abs(s.devPct); }));
    var note = inc.length + ' 个步长参与拟合，最大相对偏差 ' + maxDev.toFixed(2) + '%。';
    if (ex.length) {
      note += ' ' + ex.map(function (s) { return s.ampLabel + ' 的偏差为 ' + (s.devPct >= 0 ? '+' : '') + s.devPct.toFixed(2) + '%'; }).join('；') + '，仅作大步长对照，不参与拟合。';
    }
    $('#stepNote').textContent = note;
  }
  function initSteps() {
    var tabs = $('#stepTabs');
    if (!tabs) return;
    D.stiffness.forEach(function (r) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'pill'; b.dataset.dof = r.id; b.textContent = r.symbol;
      b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', 'false');
      tabs.appendChild(b);
    });
    tabs.addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('button[data-dof]') : null;
      if (b) renderStep(b.dataset.dof);
    });
    renderStep('x');
  }

  // ---------- six-channel sensitivity and crosstalk ----------
  var chanMode = 'crosstalk';
  function showChanCell(i, j) {
    var L = D.readout.labels;
    var el = $('#chanHover');
    if (chanMode === 'crosstalk') {
      if (i === j) {
        el.innerHTML = '对角基准：输出 <b>' + esc(L[i]) + '</b> ← 输入 <b>' + esc(L[j]) + '</b>：<b>100%</b>（该列归一化的分母）。';
      } else {
        el.innerHTML = '输入 <b>' + esc(L[j]) + '</b> → 输出 <b>' + esc(L[i]) + '</b>：<b>' + signedPct(D.readout.X[i][j]) + '</b>（逐列归一）。';
      }
    } else {
      el.innerHTML = '输入 <b>' + esc(L[j]) + '</b> → 输出 <b>' + esc(L[i]) + '</b>：<b>' + fmtHval(D.readout.H[i][j]) + '</b> pC/m（25 mm 力臂归一）。';
    }
  }
  function renderChan() {
    var H = D.readout.H, X = D.readout.X, L = D.readout.labels;
    var isXT = chanMode === 'crosstalk';
    $$('[data-chan-mode]').forEach(function (b) {
      var on = b.dataset.chanMode === chanMode;
      b.classList.toggle('active', on); b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    var maxH = 0;
    H.forEach(function (r) { r.forEach(function (v) { maxH = Math.max(maxH, Math.abs(v)); }); });
    var html = '<table class="chan-table" aria-label="六路差分通道灵敏度矩阵"><thead><tr><th class="rowh" scope="col">输出↓<br>输入→</th>';
    L.forEach(function (l) { html += '<th scope="col">' + esc(l) + '</th>'; });
    html += '</tr></thead><tbody>';
    for (var i = 0; i < 6; i++) {
      html += '<tr><th class="rowh" scope="row">' + esc(L[i]) + '</th>';
      for (var j = 0; j < 6; j++) {
        var fill, color, text, cls = 'chan-cell', aria;
        if (isXT) {
          var frac = X[i][j];
          if (i === j) { fill = '#edf7f4'; color = '#087266'; text = '100%'; cls += ' diag'; }
          else {
            var ratio = Math.min(1, Math.abs(frac) / D.readout.maxCrosstalk);
            var alpha = (0.07 + 0.83 * Math.pow(ratio, 0.85)).toFixed(3);
            fill = 'rgba(10,155,138,' + alpha + ')'; color = Number(alpha) > 0.58 ? '#fff' : '#10243b';
            text = frac * 100 === 0 ? '0' : (frac * 100).toFixed(2).replace('-', '−') + '%';
            if (Math.abs(frac) < 0.000005) cls += ' zero';
          }
          aria = '输出 ' + L[i] + '，输入 ' + L[j] + '，串扰 ' + signedPct(frac);
        } else {
          var v = H[i][j];
          var rr = Math.min(1, Math.abs(v) / maxH);
          var aa = (0.05 + 0.88 * Math.pow(rr, 0.55)).toFixed(3);
          fill = v >= 0 ? 'rgba(10,155,138,' + aa + ')' : 'rgba(223,108,79,' + aa + ')';
          color = Number(aa) > 0.58 ? '#fff' : '#10243b';
          text = fmtHval(v);
          if (i === j) cls += ' diag';
          if (Math.abs(v) < 0.00001) cls += ' zero';
          aria = '输出 ' + L[i] + '，输入 ' + L[j] + '，灵敏度 ' + fmtHval(v) + ' pC/m';
        }
        html += '<td><button type="button" class="' + cls + '" data-ri="' + i + '" data-ci="' + j + '" style="background:' + fill + ';color:' + color + '" aria-label="' + esc(aria) + '">' + text + '</button></td>';
      }
      html += '</tr>';
    }
    html += '</tbody></table>';
    $('#chanTable').innerHTML = html;
    $('#chanTitle').textContent = isXT ? '逐列归一后的串扰' : '灵敏度矩阵 H · 25 mm 力臂归一';
    $('#chanSub').textContent = isXT ? '每列除以该输入方向的对角灵敏度；对角线 = 100%（归一基准），非对角是串扰占该输入的比例。' : '输出 = 通道；输入 = 位移 / 转角。单位 pC/m（1 V 注入）；转动输入按 25 mm 力臂等效。';
    $('#chanLegendText').textContent = isXT ? '色深 = |串扰|；单位 %；悬停格子看输入 → 输出' : '色深 = |H| / 最大 |H|；青=正，珊瑚=负；悬停格子看具体值';
    var wc = D.readout.topCouplings[0];
    var wcNote = wc ? ('例如最大交叉项 ' + L[wc.from] + ' 输入 → ' + L[wc.to] + ' 输出为 ' + signedPct(wc.value) + '。') : '';
    $('#chanHover').textContent = isXT ? ('如何读：每列除以该列对角灵敏度；' + wcNote) : '单位 pC/m（25 mm 力臂归一，1 V 注入）；对角元是每个输出的灵敏度，非对角是小量。';
  }
  function initReadout() {
    var table = $('#chanTable');
    if (!table) return;
    var read = D.readout;
    $('#metricCond').textContent = read.cond.toFixed(2);
    $('#metricCrosstalk').textContent = pctUnsigned(read.maxCrosstalk);
    var wc = read.topCouplings[0];
    $('#metricWorst').textContent = read.labels[wc.from] + '→' + read.labels[wc.to];
    var svMax = read.singular[0];
    $('#svList').innerHTML = read.singular.map(function (v, i) {
      return '<div class="sv-row"><span>σ' + (i + 1) + '</span><span class="sv-track"><i style="width:' + (v / svMax * 100).toFixed(1) + '%"></i></span><span class="sv-val">' + v.toFixed(2) + '</span></div>';
    }).join('');
    $('#couplingList').innerHTML = read.topCouplings.map(function (c) {
      return '<li><span class="flow">' + esc(read.labels[c.from]) + ' 输入 → ' + esc(read.labels[c.to]) + ' 输出</span><span class="cval">' + signedPct(c.value) + '</span></li>';
    }).join('');
    $('#chanDefs').innerHTML = read.channels.map(function (c) {
      return '<div class="chan-def" title="' + esc(c.note) + '"><b>' + esc(c.symbol) + '</b><span>' + esc(c.expr) + '</span></div>';
    }).join('');
    $$('[data-chan-mode]').forEach(function (b) {
      b.addEventListener('click', function () { chanMode = b.dataset.chanMode; renderChan(); });
    });
    table.addEventListener('pointerover', function (ev) {
      var b = ev.target.closest ? ev.target.closest('.chan-cell') : null;
      if (b) showChanCell(Number(b.dataset.ri), Number(b.dataset.ci));
    });
    table.addEventListener('focusin', function (ev) {
      var b = ev.target.closest ? ev.target.closest('.chan-cell') : null;
      if (b) showChanCell(Number(b.dataset.ri), Number(b.dataset.ci));
    });
    renderChan();
  }

  // ---------- electrode explorer ----------
  function initElectrode() {
    var faces = {
      xp: [
        {n:2, left:9, top:9, w:27, h:82},
        {n:1, left:64, top:9, w:27, h:82}
      ],
      yp: [
        {n:7, left:11, top:7, w:78, h:24},
        {n:5, left:11, top:38, w:78, h:24},
        {n:8, left:11, top:69, w:78, h:24}
      ],
      zp: [
        {n:12, left:7, top:5, w:23, h:90},
        {n:11, left:70, top:5, w:23, h:90},
        {n:15, left:36, top:8, w:28, h:25},
        {n:16, left:36, top:67, w:28, h:25}
      ]
    };
    var boxes = $$('.facebox');
    boxes.forEach(function (box) {
      var cfg = faces[box.dataset.face] || [];
      cfg.forEach(function (part) {
        var p = D.plates[part.n - 1];
        var b = document.createElement('button');
        b.type = 'button'; b.className = 'faceplate ' + (p.kind === 'inject' ? 'inj' : 'sense');
        b.dataset.plate = part.n; b.textContent = p.short;
        b.style.left = part.left + '%'; b.style.top = part.top + '%';
        b.style.width = part.w + '%'; b.style.height = part.h + '%';
        b.title = p.name + ' · 与 TM 互电容 ' + p.tm.toFixed(4) + ' pF';
        b.setAttribute('aria-label', p.name + '，' + (p.kind === 'inject' ? '注入极板' : '感应极板'));
        b.addEventListener('click', function () { selectPlate(part.n); });
        box.appendChild(b);
      });
    });
    function selectPlate(n) {
      var p = D.plates[n - 1];
      $$('.faceplate').forEach(function (b) { b.classList.toggle('active', Number(b.dataset.plate) === n); });
      $('#pdId').textContent = 'PLATE ' + pad2(n) + ' · ' + (p.kind === 'inject' ? 'INJECTION' : 'SENSING');
      $('#pdName').textContent = p.name;
      $('#pdMutual').textContent = p.tm.toFixed(4) + ' pF';
      $('#pdSelf').textContent = p.self.toFixed(4) + ' pF';
      var used = D.readout.channels.filter(function (c) { return c.pos.indexOf(n) !== -1 || c.neg.indexOf(n) !== -1; });
      if (used.length) {
        $('#pdUsed').innerHTML = '参与输出通道：' + used.map(function (c) { return '<span class="tag teal">' + esc(c.symbol) + '</span>'; }).join(' ');
      } else {
        $('#pdUsed').innerHTML = '<span class="tag">注入极板 · 不进入 12 块感应板的差分组合</span>';
      }
      var detail = $('#plateDetail');
      detail.style.borderColor = p.kind === 'inject' ? '#b2dfc4' : '#c2d9f2';
    }
    selectPlate(1);
  }

  // ---------- nav state ----------
  function initNav() {
    var links = $$('.topnav a');
    if (!links.length || !('IntersectionObserver' in window)) return;
    var map = {};
    links.forEach(function (a) { map[a.getAttribute('href').slice(1)] = a; });
    var obs = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) {
          links.forEach(function (a) { a.classList.remove('active'); });
          if (map[en.target.id]) map[en.target.id].classList.add('active');
        }
      });
    }, {rootMargin: '-28% 0px -62% 0px', threshold: 0});
    Object.keys(map).forEach(function (id) { var el = document.getElementById(id); if (el) obs.observe(el); });
  }

  function init() {
    initHero();
    initMatrix();
    initStiffness();
    initSteps();
    initReadout();
    initElectrode();
    initNav();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();