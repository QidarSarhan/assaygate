/* OmniMesh motion kit. Vanilla JS, no dependencies. Config: window.__MK = {scene,c1,c2,ok,cx,alpha,light} */
(function () {
  'use strict';
  var C = window.__MK || {};
  C.scene = C.scene || 'shield'; C.c1 = C.c1 || '#f5a524'; C.c2 = C.c2 || '#ffd27a'; C.ok = C.ok || '#2bd576';
  C.cx = C.cx == null ? 0.74 : C.cx; C.alpha = C.alpha || 0.6;
  var motionPreference = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)');
  var RM = !!(motionPreference && motionPreference.matches);
  var FINE = !!(window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)').matches);
  var doc = document, root = doc.documentElement;
  var motionCallbacks = [];
  function $$(s, r) { return [].slice.call((r || doc).querySelectorAll(s)); }
  function updateMotionPreference(event) {
    RM = event.matches;
    motionCallbacks.forEach(function (callback) { callback(); });
  }
  if (motionPreference) {
    if (motionPreference.addEventListener) motionPreference.addEventListener('change', updateMotionPreference);
    else motionPreference.addListener(updateMotionPreference);
  }
  root.style.setProperty('--mk-c1', C.c1);
  root.style.setProperty('--mk-glow', C.glow || (C.c1 + '66'));

  function findHero() {
    var h = doc.querySelector('h1'); if (!h) return null;
    var best = h, e = h.parentElement, lim = Math.max(innerHeight * 1.5, 900);
    while (e && e.tagName !== 'BODY' && e.tagName !== 'MAIN' && e.tagName !== 'HTML') {
      if (e.getBoundingClientRect().height <= lim) best = e; else break;
      e = e.parentElement;
    }
    return best;
  }
  var hero = findHero();

  function initProgress() {
    var bar = doc.createElement('div'); bar.className = 'mk-progress'; bar.setAttribute('aria-hidden', 'true');
    doc.body.appendChild(bar);
    var tick = false;
    function upd() { tick = false; if (RM) return; var m = root.scrollHeight - innerHeight; root.style.setProperty('--mk-p', m > 0 ? Math.min(1, scrollY / m).toFixed(4) : 0); }
    addEventListener('scroll', function () { if (!RM && !tick) { tick = true; requestAnimationFrame(upd); } }, { passive: true });
    upd();
    motionCallbacks.push(function () { if (!RM && !tick) upd(); });
  }

  function initHeroIntro() {
    if (!hero) return;
    var sel = 'h1, h1 ~ p, .eyebrow, [class*=eyebrow], .lead, .cta, .actions, .stats, .metrics';
    var seen = [], i = 0;
    $$(sel, hero).forEach(function (el) {
      if (seen.indexOf(el) > -1 || el.closest('.term,pre,figure')) return;
      seen.push(el); el.style.setProperty('--mk-d', (0.08 * i++).toFixed(2) + 's'); el.classList.add('mk-hi');
    });
    $$('.btn.primary, .btn-primary, .cta a:first-child', hero).forEach(function (b) { b.classList.add('mk-shine'); });
  }

  function initReveal() {
    if (!('IntersectionObserver' in window)) return;
    var sel = 'section h2, section .sub, .card, article, .pipeline li, .chip, .limits li, .limits, .pane, .tabs, .title-block, .ledger, .agents-list li, footer';
    var els = $$(sel).filter(function (el) { return !(hero && hero.contains(el)); });
    els = els.filter(function (el) { return !els.some(function (o) { return o !== el && o.contains(el); }); });
    var tiltSel = '.card, .pane, article, .pipeline li, .ledger';
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (en) {
        if (!en.isIntersecting) return;
        var el = en.target; io.unobserve(el); el.classList.add('mk-in');
        if (el.classList.contains('mk-tilt')) setTimeout(function () { el.classList.add('mk-done'); }, 1100);
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' });
    els.forEach(function (el) {
      var sibs = el.parentElement ? [].slice.call(el.parentElement.children) : [el];
      el.style.setProperty('--mk-d', (Math.min(sibs.indexOf(el), 6) * 0.07).toFixed(2) + 's');
      el.classList.add('mk-rv');
      if (FINE && el.matches(tiltSel)) el.classList.add('mk-tilt');
      io.observe(el);
    });
    if (!FINE) return;
    $$('.mk-tilt').forEach(function (el) {
      el.addEventListener('pointermove', function (e) {
        if (RM) return;
        var r = el.getBoundingClientRect(), px = (e.clientX - r.left) / r.width - 0.5, py = (e.clientY - r.top) / r.height - 0.5;
        el.style.setProperty('--ry', (px * 9).toFixed(2) + 'deg'); el.style.setProperty('--rx', (-py * 7).toFixed(2) + 'deg');
      });
      el.addEventListener('pointerleave', function () { if (RM) return; el.style.setProperty('--ry', '0deg'); el.style.setProperty('--rx', '0deg'); });
    });
    motionCallbacks.push(function () {
      if (!RM) return;
      $$('.mk-tilt').forEach(function (el) {
        el.style.removeProperty('--rx');
        el.style.removeProperty('--ry');
      });
    });
  }

  function initCounters() {
    if (!('IntersectionObserver' in window)) return;
    var leaves = $$('.stats *, .metrics *, .facts *, [class*=stat] *').filter(function (el) {
      return el.children.length === 0 && /^\d{1,4}$/.test(el.textContent.trim());
    });
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (en) {
        if (RM || !en.isIntersecting) return; io.unobserve(en.target);
        leaves.splice(leaves.indexOf(en.target), 1);
        var el = en.target, n = parseInt(el.textContent.trim(), 10), t0 = performance.now();
        el.setAttribute('aria-label', String(n));
        (function step(now) {
          var p = RM ? 1 : Math.min(1, (now - t0) / 1100), v = 1 - Math.pow(1 - p, 3);
          el.textContent = String(Math.round(n * v));
          if (p < 1) requestAnimationFrame(step);
        })(t0);
      });
    }, { threshold: 0.6 });
    function applyMotionPreference() {
      if (RM) io.disconnect();
      else leaves.forEach(function (el) { io.observe(el); });
    }
    applyMotionPreference();
    motionCallbacks.push(applyMotionPreference);
  }

  /* ---------- 3D scenes: each returns {n:[[x,y,z]], e:[[i,j]], dn:dotCount, polys?, upd?(t)} ---------- */
  var B = {};
  B.shield = function () {
    var P = [[0, -1.15], [.95, -.78], [.95, .22], [.6, .88], [0, 1.2], [-.6, .88], [-.95, .22], [-.95, -.78]], Z = [-.34, 0, .34], n = [], e = [], L = P.length, i, k;
    for (k = 0; k < 3; k++) P.forEach(function (p) { var s = 1 - Math.abs(Z[k]) * .35; n.push([p[0] * s, p[1] * s, Z[k]]); });
    for (k = 0; k < 3; k++) for (i = 0; i < L; i++) { e.push([k * L + i, k * L + (i + 1) % L]); if (k < 2) e.push([k * L + i, (k + 1) * L + i]); }
    var c = n.length; n.push([0, 0, 0]); for (i = 0; i < L; i++) e.push([c, L + i]);
    var sh = []; for (i = 0; i <= 8; i++) { var a = Math.PI * i / 8; sh.push(n.length); n.push([Math.cos(a) * .2, -.05 - Math.sin(a) * .26, 0]); }
    for (i = 0; i < 8; i++) e.push([sh[i], sh[i + 1]]);
    var bx = [[-.3, -.05], [.3, -.05], [.3, .5], [-.3, .5]].map(function (q) { n.push([q[0], q[1], 0]); return n.length - 1; });
    for (i = 0; i < 4; i++) e.push([bx[i], bx[(i + 1) % 4]]);
    return { n: n, e: e, dn: n.length };
  };
  B.arch = function () {
    var n = [], e = [], R = 1, seg = 16, i;
    [-.45, .45].forEach(function (z) {
      var s = n.length; for (i = 0; i <= seg; i++) { var a = Math.PI * i / seg; n.push([Math.cos(a) * R, -Math.sin(a) * R, z]); }
      for (i = 0; i < seg; i++) e.push([s + i, s + i + 1]);
      var l = n.length; n.push([R, 0, z], [R, 1.25, z], [-R, 0, z], [-R, 1.25, z]);
      e.push([s, l], [l, l + 1], [s + seg, l + 2], [l + 2, l + 3]);
    });
    var half = seg + 5; for (i = 0; i <= seg; i += 2) e.push([i, half + i]);
    var dn = n.length, g = n.length;
    for (i = -3; i <= 3; i++) n.push([i * .5, 1.25, -1.3], [i * .5, 1.25, 1.3], [-1.6, 1.25, i * .43], [1.6, 1.25, i * .43]);
    for (i = 0; i < 7; i++) e.push([g + i * 4, g + i * 4 + 1], [g + i * 4 + 2, g + i * 4 + 3]);
    return { n: n, e: e, dn: dn };
  };
  B.mask = function () {
    var P = [], n = [], i, base = [];
    for (i = 0; i < 7; i++) { var y = -1 + i * .33, w = .5 + ((i * 37) % 7) / 7 * .9, z = ((i % 3) - 1) * .35; base.push(w); P.push({ y: y, z: z, w: w, k: 'bar' }); }
    n.push([1.25, .1, .4]);
    return { n: n, e: [], dn: 1, polys: P, focus: 0, upd: function (t) { P.forEach(function (p, i) { p.w = base[i] * (.7 + .3 * Math.sin(t * .9 + i * .8)); }); } };
  };
  B.lattice = function () {
    var n = [], e = [], cols = 5, rows = 4, s = .55, r, c, k;
    for (r = 0; r < rows; r++) for (c = 0; c < cols; c++) {
      var cx = (c - (cols - 1) / 2) * s * 2, cy = (r - (rows - 1) / 2) * s * 2, b = n.length;
      for (k = 0; k < 8; k++) { var a = Math.PI / 4 * k; n.push([cx + Math.cos(a) * s * .9, cy + Math.sin(a) * s * .9, 0]); }
      for (k = 0; k < 8; k++) e.push([b + k, b + (k + 3) % 8]);
    }
    return { n: n, e: e, dn: n.length, upd: function (t) { n.forEach(function (v) { v[2] = Math.sin(v[0] * 1.3 + t) * .06 + Math.cos(v[1] * 1.1 - t * .8) * .05; }); } };
  };
  B.diff = function () {
    var P = [], n = [], e = [], i;
    [-.55, .55].forEach(function (z, pl) {
      for (i = 0; i < 8; i++) {
        var w = .4 + ((i * 53 + pl * 17) % 9) / 9 * .7, hot = i === 3;
        P.push({ y: -1 + i * .28, z: z, x0: -1.1, w: w * 2, h: .12, k: hot ? (pl ? 'add' : 'del') : 'ctx' });
      }
    });
    for (i = 0; i < 8; i++) { n.push([-1.1, -1 + i * .28 + .06, -.55], [-1.1, -1 + i * .28 + .06, .55]); e.push([2 * i, 2 * i + 1]); }
    return { n: n, e: e, dn: n.length, polys: P };
  };
  B.grid = function () {
    var n = [], e = [], W = 13, H = 8, x, y;
    for (y = 0; y < H; y++) for (x = 0; x < W; x++) n.push([(x - (W - 1) / 2) * .2, (y - (H - 1) / 2) * .2, 0]);
    for (y = 0; y < H; y++) for (x = 0; x < W; x++) { var i = y * W + x; if (x < W - 1) e.push([i, i + 1]); if (y < H - 1) e.push([i, i + W]); }
    return { n: n, e: e, dn: n.length, upd: function (t) { for (var i = 0; i < n.length; i++) { var gx = i % W, gy = (i / W) | 0; n[i][2] = Math.sin(gx * .55 + t * 1.1) * .18 + Math.cos(gy * .7 - t * .9) * .14; } } };
  };
  var CFG = {
    shield: { b: B.shield, ax: -.12, ay: .3, amp: .32, sc: 1 },
    arch: { b: B.arch, ax: -.42, ay: .6, amp: .45, sc: .78 },
    mask: { b: B.mask, ax: -.25, ay: .35, amp: .4, sc: .95 },
    lattice: { b: B.lattice, ax: -.95, ay: .25, amp: .35, sc: .62 },
    diff: { b: B.diff, ax: -.2, ay: .65, amp: .35, sc: .9 },
    grid: { b: B.grid, ax: -.85, ay: .35, amp: .4, sc: .85 }
  };

  function rgb(h) { h = h.replace('#', ''); if (h.length === 3) h = h.replace(/(.)/g, '$1$1'); return [parseInt(h.substr(0, 2), 16), parseInt(h.substr(2, 2), 16), parseInt(h.substr(4, 2), 16)]; }
  function rgba(c, a) { return 'rgba(' + c[0] + ',' + c[1] + ',' + c[2] + ',' + Math.max(0, Math.min(1, a)).toFixed(3) + ')'; }

  function initScene() {
    if (C.scene === 'none' || !hero) return; var cfg = CFG[C.scene] || CFG.shield;
    var canvas = doc.createElement('canvas'); canvas.className = 'mk-scene'; canvas.setAttribute('aria-hidden', 'true');
    var fallback = doc.createElement('span'); fallback.className = 'mk-scene-fallback'; canvas.appendChild(fallback);
    hero.classList.add('mk-hero'); hero.insertBefore(canvas, hero.firstChild);
    if (C.hide) $$(C.hide).forEach(function (el) { el.style.display = 'none'; });
    var ctx = canvas.getContext('2d'); if (!ctx) return;
    var sc = cfg.b(), c1 = rgb(C.c1), c2 = rgb(C.c2 || C.c1), ok = rgb(C.ok), red = rgb('#ff5d6c');
    var W = 0, H = 0, CX = 0, CY = 0, S = 0, dpr = 1, D = 3.4, ax = cfg.ax, ay = cfg.ay, mx = .5, my = .5;
    var vis = true, frames = 0, slow = 0, last = 0, stopped = false, narrow = false;
    var frameId;
    window.__MKstats = { frames: 0, scene: C.scene, slow: 0, rm: RM };

    function size() {
      dpr = Math.min(window.devicePixelRatio || 1, 2); W = hero.clientWidth; H = hero.clientHeight; narrow = W < 720;
      canvas.width = Math.max(1, Math.round(W * dpr)); canvas.height = Math.max(1, Math.round(H * dpr));
      CX = W * (narrow ? .5 : C.cx); CY = H * (narrow ? .5 : (C.cy == null ? .5 : C.cy));
      S = (narrow ? Math.min(W * .34, H * .26) : Math.min(W * .3, H * .4)) * cfg.sc * (C.size || 1);
    }
    function pr(v) {
      var cy = Math.cos(ay), sy = Math.sin(ay), x1 = v[0] * cy + v[2] * sy, z1 = -v[0] * sy + v[2] * cy;
      var cx = Math.cos(ax), sx = Math.sin(ax), y2 = v[1] * cx - z1 * sx, z2 = v[1] * sx + z1 * cx, s = D / (D + z2);
      return [CX + x1 * S * s, CY + y2 * S * s, s];
    }
    function depthA(s) { return Math.max(.12, Math.min(1, (s - .6) * 1.6)); }
    function draw(t) {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
      var A = C.alpha * (narrow ? .55 : 1), i, P = sc.n.map(pr);
      if (sc.polys) {
        sc.polys.forEach(function (p) {
          var x0 = p.x0 != null ? p.x0 : -p.w, ww = p.x0 != null ? p.w : p.w * 2, h = p.h || .2;
          var q = [[x0, p.y, p.z], [x0 + ww, p.y, p.z], [x0 + ww, p.y + h, p.z], [x0, p.y + h, p.z]].map(pr), col = c1, fa = .32;
          if (p.k === 'add') { col = ok; fa = .85; } else if (p.k === 'del') { col = red; fa = .85; } else if (p.k === 'ctx') { fa = .13; }
          ctx.beginPath(); ctx.moveTo(q[0][0], q[0][1]); for (var k = 1; k < 4; k++) ctx.lineTo(q[k][0], q[k][1]); ctx.closePath();
          ctx.fillStyle = rgba(col, fa * A * 1.6); ctx.fill(); ctx.strokeStyle = rgba(col, .55 * A); ctx.lineWidth = 1; ctx.stroke();
        });
      }
      ctx.lineWidth = 1.2;
      sc.e.forEach(function (ed) {
        var a = P[ed[0]], b = P[ed[1]]; ctx.strokeStyle = rgba(c1, A * .85 * depthA((a[2] + b[2]) / 2));
        ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke();
      });
      var pulse = (t * .32) % 1, dn = sc.dn || 0;
      for (i = 0; i < dn; i++) {
        var p = P[i], d = Math.abs(i / dn - pulse); d = Math.min(d, 1 - d); var hot = d < .045;
        ctx.beginPath(); ctx.arc(p[0], p[1], (hot ? 4.2 : 2.3) * p[2], 0, 6.2832);
        ctx.fillStyle = rgba(hot ? ok : c2, (hot ? .95 : .8) * A * depthA(p[2]) * 1.2); ctx.fill();
        if (hot) { ctx.beginPath(); ctx.arc(p[0], p[1], 11 * p[2], 0, 6.2832); ctx.strokeStyle = rgba(ok, .4 * A); ctx.stroke(); }
      }
      if (sc.focus != null) {
        var f = P[sc.focus], r = 7 + 3 * Math.sin(t * 3); ctx.beginPath(); ctx.arc(f[0], f[1], r, 0, 6.2832);
        ctx.strokeStyle = rgba(ok, .9 * A); ctx.lineWidth = 1.6; ctx.stroke(); ctx.fillStyle = rgba(ok, .9 * A); ctx.beginPath(); ctx.arc(f[0], f[1], 3, 0, 6.2832); ctx.fill();
      }
    }
    function frame(now) {
      if (RM || stopped) return;
      if (!vis || doc.hidden) { last = 0; frameId = requestAnimationFrame(frame); return; }
      var t = now / 1000;
      if (last) { var dt = now - last; if (dt > 34) slow++; else if (slow > 0) slow--; if (slow > 45) { if (dpr > 1) { dpr = 1; size(); slow = 0; } else { stopped = true; return; } } }
      last = now; frames++; window.__MKstats.frames = frames; window.__MKstats.slow = slow;
      if (sc.upd) sc.upd(t);
      ax += (cfg.ax + (my - .5) * -.4 - ax) * .06;
      ay += (cfg.ay + Math.sin(t * .4) * cfg.amp + (mx - .5) * .8 - ay) * .06;
      draw(t); frameId = requestAnimationFrame(frame);
    }
    function staticScene() {
      if (sc.upd) sc.upd(2.2);
      ax = cfg.ax; ay = cfg.ay;
      draw(2.2);
    }
    function resize() { size(); if (RM) staticScene(); else if (stopped) draw(2.2); }
    if (window.ResizeObserver) new ResizeObserver(resize).observe(hero); else addEventListener('resize', resize);
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { vis = es[0].isIntersecting; }, { threshold: 0 }).observe(hero);
    if (FINE) addEventListener('pointermove', function (e) { if (RM) return; var r = hero.getBoundingClientRect(); mx = Math.max(0, Math.min(1, (e.clientX - r.left) / Math.max(1, r.width))); my = Math.max(0, Math.min(1, (e.clientY - r.top) / Math.max(1, r.height))); }, { passive: true });
    function applyMotionPreference() {
      window.__MKstats.rm = RM;
      cancelAnimationFrame(frameId);
      if (RM) {
        last = 0; slow = 0; mx = .5; my = .5;
        staticScene();
      } else if (!stopped) {
        frameId = requestAnimationFrame(frame);
      }
    }
    size();
    applyMotionPreference();
    motionCallbacks.push(applyMotionPreference);
  }


  function initFloat() {
    if (!C.float) return;
    var el = doc.querySelector(C.float); if (!el) return;
    var rtl = root.dir === 'rtl' || doc.body.dir === 'rtl', sgn = rtl ? -1 : 1, mx = 0, my = 0, cx = 0, cy = 0, vis = true;
    var frameId;
    var originalStyle = { transform: el.style.transform, willChange: el.style.willChange, transformStyle: el.style.transformStyle };
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { vis = es[0].isIntersecting; }).observe(el);
    if (FINE) addEventListener('pointermove', function (e) { if (RM) return; mx = (e.clientX / innerWidth - .5) * 2; my = (e.clientY / innerHeight - .5) * 2; }, { passive: true });
    function loop() {
      if (RM) return;
      if (vis && !doc.hidden) {
        cx += (mx - cx) * .08; cy += (my - cy) * .08;
        var ry = sgn * cx * -2.2, rx = cy * 1.6;
        el.style.transform = (Math.abs(ry) + Math.abs(rx) < .03) ? 'none' : 'perspective(1500px) rotateX(' + rx.toFixed(2) + 'deg) rotateY(' + ry.toFixed(2) + 'deg)';
      }
      frameId = requestAnimationFrame(loop);
    }
    function applyMotionPreference() {
      cancelAnimationFrame(frameId);
      if (RM) {
        mx = 0; my = 0; cx = 0; cy = 0;
        Object.assign(el.style, originalStyle);
      } else {
        el.style.willChange = 'transform'; el.style.transformStyle = 'preserve-3d';
        loop();
      }
    }
    applyMotionPreference();
    motionCallbacks.push(applyMotionPreference);
  }

  function boot() {
    RM = !!(motionPreference && motionPreference.matches);
    try { initProgress(); initHeroIntro(); initReveal(); initCounters(); initScene(); initFloat(); } catch (err) { if (window.console) console.warn('motion-kit', err); }
  }
  if (doc.readyState === 'loading') doc.addEventListener('DOMContentLoaded', boot); else boot();
})();
