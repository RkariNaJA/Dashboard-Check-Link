/* Link Watch - motion. Floating status orbs pushed away by the pointer,
   rising bubbles, the donut tilting to the cursor, glass tiles that lean,
   and the Links/Jobs switch: implode, load the other view, explode.

   It only decorates: every number and state comes from the page the server
   rendered, and nothing here changes a form, a link or a pop-up. One
   requestAnimationFrame loop, paused while the tab is hidden. With reduced
   motion asked for, it does nothing at all. GSAP is static/vendor/gsap.min.js;
   without it the field still moves, only the choreography is skipped. */
(function () {
  'use strict';

  var root = document.documentElement;
  var body = document.body;
  var G = window.gsap || null;

  function clearGates() { root.classList.remove('lw-entering', 'lw-arriving'); }
  function flag(key, value) {               // sessionStorage, never throws
    try {
      if (value === undefined) return sessionStorage.getItem(key);
      if (value === null) sessionStorage.removeItem(key);
      else sessionStorage.setItem(key, value);
    } catch (e) { /* private mode: no entrance memory, that is fine */ }
    return null;
  }

  var fx = document.getElementById('lw-fx');
  if (!root.classList.contains('lw-motion') || !fx) { clearGates(); return; }
  var bubbleLayer = fx.querySelector('.lw-bubbles');
  var layerBg = fx.querySelector('.lw-orbs-bg');
  var layerFg = fx.querySelector('.lw-orbs-fg');

  // Field colours per view - the same stops as body in motion.css.
  var THEMES = {
    links: { inner: '#2a2880', mid: '#121238', outer: '#07071A' },
    jobs:  { inner: '#4a2380', mid: '#1d1240', outer: '#07071A' },
    alert: '#5a2340'
  };
  var COLORS = { ok: '#4FD68A', bad: '#FF6A5A', wait: '#6D6E8C',
                 amb1: '#5E5CF0', amb2: '#A855F7' };

  // Orb homes: [left %, top % of the viewport, size px]. Status orbs sit
  // in front, small ambient indigo/violet ones float behind them. Homes
  // keep off the hero's count, donut and figure cards: the gap beside the
  // count, and the open space below the hero. Down orbs are sorted first,
  // so they get the big open spot lower right.
  var FG_SLOTS = [[64, 74, 96], [36, 36, 52], [42, 18, 40], [84, 68, 70],
                  [50, 86, 60], [30, 88, 74], [93, 86, 56], [76, 92, 46],
                  [58, 60, 44], [96, 72, 48], [22, 96, 40], [70, 56, 40]];
  var BG_SLOTS = [[30, 50, 34], [97, 46, 30], [52, 58, 38], [40, 80, 34]];
  var DUR = [5, 7, 6, 8, 5.5, 6.5, 9, 11, 10];   // float periods, s

  // ------------------------------------------------------------ 1. orbs

  var orbs = [];

  function pageStates() {
    // Links view: one dot per app in the group boxes; Jobs view: the
    // band's fleet strip. Down first, so a cap never hides a down app.
    if (!body.classList.contains('lw-dash')) return [];
    var sel = body.classList.contains('lw-jobs') ? '.band-head .fleet span' : '.group-fleet span';
    var states = Array.prototype.map.call(document.querySelectorAll(sel), function (s) {
      return s.classList.contains('is-bad') ? 'bad' : s.classList.contains('is-ok') ? 'ok' : 'wait';
    });
    states.sort(function (a, b) { return (b === 'bad') - (a === 'bad'); });
    return states.slice(0, FG_SLOTS.length);
  }

  function makeOrb(layer, slot, kind, base) {
    var size = slot[2] * (kind === 'bad' ? 1.2 : 1);
    var el = document.createElement('div');
    el.className = 'lw-orb is-' + kind;
    el.style.width = el.style.height = size + 'px';
    el.style.setProperty('--c', COLORS[kind]);
    layer.appendChild(el);
    orbs.push({ el: el, slot: slot, size: size, base: base, fg: layer === layerFg,
                i: orbs.length, hx: 0, hy: 0, rx: 0, ry: 0,
                pull: 0, scale: 1, op: 1 });
  }

  function placeHomes() {
    orbs.forEach(function (o) {
      o.hx = o.slot[0] / 100 * window.innerWidth;
      o.hy = o.slot[1] / 100 * window.innerHeight;
    });
  }

  // Only the dashboard gets the moving field. Manage, Edit and a job's page
  // are places to type and read: they keep the colour, nothing drifts.
  var calm = !body.classList.contains('lw-dash');
  if (!calm) {
    BG_SLOTS.forEach(function (slot, i) { makeOrb(layerBg, slot, i % 2 ? 'amb2' : 'amb1', 0.5); });
    pageStates().forEach(function (kind, i) { makeOrb(layerFg, FG_SLOTS[i], kind, 0.88); });
  }
  placeHomes();
  window.addEventListener('resize', placeHomes);

  // --------------------------------------------------- 2. pointer + tiles

  var mouse = { x: 0, y: 0, px: -1e4, py: -1e4 };   // far away = no push
  var cur = { x: 0, y: 0 };
  var hoverTile = null;

  function resetTile(t) { t.style.removeProperty('--tx'); t.style.removeProperty('--ty'); }

  document.addEventListener('pointermove', function (e) {
    mouse.x = e.clientX / window.innerWidth - 0.5;
    mouse.y = e.clientY / window.innerHeight - 0.5;
    mouse.px = e.clientX;
    mouse.py = e.clientY;

    // a tile leans toward the cursor, at most 4 degrees
    var t = e.pointerType === 'mouse' && e.target.closest ? e.target.closest('.group-box, .app') : null;
    if (t !== hoverTile) { if (hoverTile) resetTile(hoverTile); hoverTile = t; }
    if (!t) return;
    var r = t.getBoundingClientRect();
    t.style.setProperty('--tx', (((e.clientX - r.left) / r.width - 0.5) * 8).toFixed(2) + 'deg');
    t.style.setProperty('--ty', ((0.5 - (e.clientY - r.top) / r.height) * 8).toFixed(2) + 'deg');
  });
  root.addEventListener('mouseleave', function () {
    mouse.x = mouse.y = 0; mouse.px = mouse.py = -1e4;
    if (hoverTile) { resetTile(hoverTile); hoverTile = null; }
  });

  // ------------------------------------------------- 3. the frame loop

  // The hero: the donut on the Links view, the fleet strip on Jobs.
  var hero = document.querySelector('.donut') || document.querySelector('.band-head .fleet');
  var heroIsDonut = !!(hero && hero.classList.contains('donut'));
  var spin = { deg: 0, blur: 0 };
  var switching = false;

  function frame() {
    var t = performance.now() / 1000;
    cur.x += (mouse.x - cur.x) * 0.05;
    cur.y += (mouse.y - cur.y) * 0.05;

    if (hero) {
      var tx = -cur.y * 16, ty = cur.x * 24;
      hero.style.transform = heroIsDonut
        ? 'rotateX(' + tx + 'deg) rotateY(' + (ty + spin.deg) + 'deg)'
        : 'perspective(700px) rotateX(' + (tx + spin.deg) + 'deg) rotateY(' + ty + 'deg)';
      hero.style.filter = spin.blur > 0.05 ? 'blur(' + spin.blur.toFixed(2) + 'px)' : '';
    }

    var fgX = cur.x * 60, fgY = cur.y * 60, bgX = cur.x * -30, bgY = cur.y * -30;
    layerFg.style.transform = 'translate(' + fgX + 'px,' + fgY + 'px)';
    layerBg.style.transform = 'translate(' + bgX + 'px,' + bgY + 'px)';

    var cx = window.innerWidth / 2, cy = window.innerHeight / 2;
    for (var n = 0; n < orbs.length; n++) {
      var o = orbs[n];
      var lx = o.fg ? fgX : bgX, ly = o.fg ? fgY : bgY;
      var dur = DUR[o.i % 9];
      var floatY = Math.sin((t + o.i * 0.7) * (Math.PI * 2 / dur)) * 15;

      // push away from the pointer: 400px radius, strength 80, eased 0.1
      var dx = mouse.px - (o.hx + lx + o.rx);
      var dy = mouse.py - (o.hy + ly + o.ry + floatY);
      var d = Math.sqrt(dx * dx + dy * dy), pushX = 0, pushY = 0;
      if (d < 400 && d > 0.5 && !switching) {
        var force = (400 - d) / 400;
        pushX = dx / d * force * -80;
        pushY = dy / d * force * -80;
      }
      o.rx += (pushX - o.rx) * 0.1;
      o.ry += (pushY - o.ry) * 0.1;

      // pull: 0 = at home, 1 = in the middle of the screen (implode)
      var px = o.hx + o.rx, py = o.hy + o.ry + floatY;
      px += (cx - lx - px) * o.pull;
      py += (cy - ly - py) * o.pull;
      o.el.style.transform = 'translate3d(' + (px - o.size / 2).toFixed(1) + 'px,' +
        (py - o.size / 2).toFixed(1) + 'px,0) scale(' + o.scale.toFixed(3) + ')';
      o.el.style.opacity = (o.op * o.base).toFixed(3);
    }
    raf = requestAnimationFrame(frame);
  }

  // ------------------------------------------------------- 4. bubbles

  var live = 0;
  function bubble() {
    if (live >= 25) return;
    var b = document.createElement('span');
    var size = Math.random() * 20 + 10;
    b.className = 'lw-bubble';
    b.style.width = b.style.height = size + 'px';
    b.style.left = Math.random() * 100 + '%';
    b.style.setProperty('--o', (Math.random() * 0.4 + 0.2).toFixed(2));
    b.style.animationDuration = (Math.random() * 6 + 4).toFixed(2) + 's';
    b.addEventListener('animationend', function () { b.remove(); live--; });
    bubbleLayer.appendChild(b);
    live++;
  }

  var raf = 0, timer = 0;
  function start() {
    if (calm && !hero) return;          // nothing on this page moves
    if (!raf) raf = requestAnimationFrame(frame);
    if (!timer && !calm) timer = setInterval(bubble, 400);
  }
  function stop() {
    cancelAnimationFrame(raf); raf = 0;
    clearInterval(timer); timer = 0;
  }
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) stop(); else start();
  });

  // ------------------------------------- 5. Links | Jobs choreography

  function themeVars(view, alert) {
    var th = THEMES[view];
    return { '--fx-inner': alert ? THEMES.alert : th.inner,
             '--fx-mid': th.mid, '--fx-outer': th.outer };
  }

  var toggle = document.querySelector('.view-toggle');
  if (toggle && G) {
    toggle.addEventListener('click', function (e) {
      var a = e.target.closest('a');
      // a new tab, the tab already shown: the browser does it
      if (!a || a.classList.contains('active') || e.button !== 0 ||
          e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      if (switching) return;
      switching = true;
      var toJobs = /[?&]view=jobs\b/.test(a.getAttribute('href'));
      var alert = body.getAttribute(toJobs ? 'data-alert-jobs' : 'data-alert-links') === '1';

      // phase 1: the field turns, the hero spins up and blurs, orbs implode
      G.to(body, Object.assign({ duration: 0.6, ease: 'power2.inOut' },
                               themeVars(toJobs ? 'jobs' : 'links', alert)));
      G.to(spin, { deg: 360, blur: 15, duration: 0.6, ease: 'power2.in' });
      G.to(orbs, { pull: 1, scale: 0.1, op: 0, duration: 0.5, ease: 'power2.in', stagger: 0.01 });
      G.delayedCall(0.62, function () {
        flag('lwSwitch', '1');
        location.href = a.href;
      });
    });
  }

  // Back button from the next view restores this page from the cache,
  // still imploded: put it back as it was.
  window.addEventListener('pageshow', function (e) {
    if (!e.persisted) return;
    switching = false;
    spin.deg = 0; spin.blur = 0;
    orbs.forEach(function (o) { o.pull = 0; o.scale = 1; o.op = 1; });
    ['--fx-inner', '--fx-mid', '--fx-outer'].forEach(function (v) { body.style.removeProperty(v); });
  });

  // phase 2 (after a switch) and the first-visit entrance: orbs burst out
  // from the middle of the screen to their homes
  function explode(delay) {
    if (!orbs.length) return;           // calm pages have none
    orbs.forEach(function (o) { o.pull = 1; o.scale = 0.1; o.op = 0; });
    G.to(orbs, { pull: 0, scale: 1, op: 1, duration: 0.9, ease: 'back.out(1.5)',
                 stagger: 0.03, delay: delay });
  }

  function arrive() {
    spin.deg = 360; spin.blur = 15;
    G.to(spin, { deg: 720, blur: 0, duration: 1.5, ease: 'back.out(0.7)',
                 onComplete: function () { spin.deg = 0; } });
    explode(0);
  }

  function countUp(el, delay) {
    var node = el.firstChild;
    if (!node || node.nodeType !== 3 || !/^\s*[\d,]+\s*$/.test(node.nodeValue)) return;
    var text = node.nodeValue, target = parseInt(text.replace(/[,\s]/g, ''), 10);
    var box = { v: 0 };
    node.nodeValue = '0';
    G.to(box, { v: target, duration: 1.2, delay: delay, ease: 'power2.out',
                onUpdate: function () { node.nodeValue = Math.round(box.v).toLocaleString('en-US'); },
                onComplete: function () { node.nodeValue = text; } });
  }

  function enter() {
    var h1 = document.querySelector('.band-head h1');
    var side = document.querySelectorAll('.band-head .figures, .band-head .health-key, ' +
                                         '.band-head .band-note, .band-head .hero-sub');
    if (h1) G.fromTo(h1, { opacity: 0, y: 16 }, { opacity: 1, y: 0, duration: 0.9, ease: 'power3.out',
                                                  clearProps: 'transform' });
    if (side.length) G.fromTo(side, { opacity: 0 }, { opacity: 1, duration: 0.9, delay: 0.25, stagger: 0.1 });
    document.querySelectorAll('.donut-seg').forEach(function (seg, i) {
      G.fromTo(seg, { attr: { 'stroke-dasharray': '0 100' } },
               { attr: { 'stroke-dasharray': seg.getAttribute('stroke-dasharray') },
                 duration: 1.2, delay: 0.2 + i * 0.15, ease: 'power2.out' });
    });
    document.querySelectorAll('.hero-num, .band-head .stat-value, .donut-num').forEach(function (el) {
      countUp(el, 0.3);
    });
    explode(0.3);
  }

  // A group box opened: its tiles rise in, the orbs pulse once.
  function groupIn() {
    var tiles = document.querySelectorAll('.app-group .app');
    if (!tiles.length) return;
    tiles.forEach(function (t, i) { t.style.setProperty('--i', i); });
    body.classList.add('lw-group-in');
    setTimeout(function () { body.classList.remove('lw-group-in'); }, tiles.length * 60 + 700);
    if (G && orbs.length) G.to(orbs, { scale: 1.25, duration: 0.25, yoyo: true, repeat: 1,
                        ease: 'power2.out', stagger: 0.02 });
  }
  document.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('.group-box')) flag('lwGroup', '1');
  });

  // ------------------------------------------------------------ 6. go

  var arriving = flag('lwSwitch') === '1';
  var entering = root.classList.contains('lw-entering');
  var grouping = flag('lwGroup') === '1';
  flag('lwSwitch', null);
  flag('lwGroup', null);
  flag('lwSeen', '1');
  clearGates();                 // un-hide first; the tweens below set their own start

  if (G && arriving) arrive();
  else if (G && entering) enter();
  if (grouping) groupIn();
  start();
})();
