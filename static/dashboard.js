/* Link Watch dashboard: search, the filters, favorites and the minute
   reload. Loaded by every page with app cards (the dashboard and Your
   Systems) through templates/_page_script.html, which first sets T, the
   words in the visitor's language. */
(function () {
  function fill(text, values) {
    return text.replace(/\{(\w+)\}/g, function (m, k) { return k in values ? values[k] : m; });
  }

  // ---- opening a group keeps your place on the page ---------------------
  // A group box is a plain link (?group=...), so the page reloads and would
  // land back at the top. Remember how far down it was and return there.
  var SCROLL_KEY = 'hta-link-watch-scroll';
  try {
    var kept = JSON.parse(sessionStorage.getItem(SCROLL_KEY) || 'null');
    sessionStorage.removeItem(SCROLL_KEY);
    if (kept && kept.to === location.pathname + location.search) {
      window.scrollTo(0, kept.y);
    }
  } catch (e) {}
  document.addEventListener('click', function (e) {
    var box = e.target.closest('.group-box');
    // a new tab (Ctrl / middle click) leaves this page where it is anyway
    if (!box || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    var to = new URL(box.href, location.href);
    try {
      sessionStorage.setItem(SCROLL_KEY, JSON.stringify(
        { to: to.pathname + to.search, y: window.scrollY }));
    } catch (e2) {}
  });

  // ---- search, the four filters and favorites (links view only) -------
  var search = document.getElementById('app-search');
  var results = document.getElementById('app-results');
  var favBtn = document.getElementById('fav-toggle');
  var params = new URLSearchParams(location.search);
  // The dashboard lists every app and has the Favorites view; Your Systems
  // has search and a Type filter over its own few cards only.
  var onDashboard = !!document.querySelector('.group-view');
  var favMode = onDashboard && params.get('fav') === '1';
  var FILTERS = ['type', 'g', 'stage', 'dept'];   // the dropdowns' data-f
  function picker(key) { return document.querySelector('.finder select[data-f="' + key + '"]'); }
  var filt = {};
  // only the dropdowns this page has: a stray ?dept= must not hide cards
  FILTERS.forEach(function (k) { filt[k] = picker(k) ? params.get(k) || '' : ''; });

  function pickedLabel(key) {
    var sel = picker(key);
    return sel && sel.selectedIndex > 0 ? sel.options[sel.selectedIndex].text : filt[key];
  }
  // a system the Hub marks '*' is used by every department
  function inDept(depts, dept) {
    return depts === '*' || (',' + depts + ',').indexOf(',' + dept + ',') >= 0;
  }

  function paintStars() {
    var favs = LW.read();
    document.querySelectorAll('.fav-btn').forEach(function (b) {
      var on = favs.indexOf(b.dataset.fav) >= 0;
      b.setAttribute('aria-pressed', on);
      b.setAttribute('aria-label', fill(on ? T.removeFav : T.addFav, { name: b.dataset.name }));
      b.title = on ? T.removeFavShort : T.addFavShort;
    });
    LW.paintCount();
  }

  function apply() {
    var q = search.value.trim();
    var words = q.toLowerCase().split(/\s+/).filter(Boolean);
    var favs = LW.read();
    var shown = 0;
    var anyFilter = false;
    FILTERS.forEach(function (k) {
      var sel = picker(k);
      if (sel) { sel.value = filt[k]; sel.classList.toggle('is-on', !!filt[k]); }
      if (filt[k]) anyFilter = true;
    });
    document.documentElement.classList.toggle('is-filtering', favMode || words.length > 0 || anyFilter);
    results.querySelectorAll('.app').forEach(function (t) {
      var ok = (!favMode || favs.indexOf(t.dataset.id) >= 0) &&
               (!filt.type || t.dataset.type === filt.type) &&
               (!filt.g || t.dataset.group === filt.g) &&
               (!filt.stage || t.dataset.stage === filt.stage) &&
               (!filt.dept || inDept(t.dataset.depts, filt.dept)) &&
               words.every(function (w) { return t.dataset.search.indexOf(w) >= 0; });
      t.hidden = !ok;
      if (ok) shown++;
    });
    var title = document.getElementById('results-title');     // the dashboard's
    if (title) title.textContent =
      favMode ? (words.length ? fill(T.favsMatching, { q: q }) : T.yourFavs)
              : (words.length ? fill(T.resultsFor, { q: q }) : T.results);
    document.getElementById('results-note').textContent =
      fill(shown === 1 ? T.oneApp : T.manyApps, { n: shown }) + (favMode ? ' · ' + T.favAgain : '');
    var empty = document.getElementById('results-empty');
    empty.hidden = shown > 0;
    empty.firstElementChild.textContent = favMode && !favs.length ? T.noFavs
      : (words.length ? fill(T.noMatch, { q: q }) : T.noFilterMatch);
    if (onDashboard) {
      favBtn.classList.toggle('active', favMode);
      favBtn.setAttribute('aria-pressed', favMode);
      // Favorites lives in the top bar's Menu: light the Menu button too
      var menuBtn = document.querySelector('#main-menu summary');
      if (menuBtn) menuBtn.classList.toggle('active', favMode);
    }

    // say what is filtered, with one button to clear it all
    var active = [];
    if (favMode) active.push(T.favorites);
    FILTERS.forEach(function (k) { if (filt[k]) active.push(pickedLabel(k)); });
    if (q) active.push('“' + q + '”');
    document.getElementById('fpanel').hidden = !active.length;
    document.getElementById('fpanel-text').textContent = T.filteredBy + ' ' + active.join(' · ');

    // keep it in the URL, so the minute reload comes back to the same view
    if (q) params.set('q', q); else params.delete('q');
    if (favMode) params.set('fav', '1'); else params.delete('fav');
    FILTERS.forEach(function (k) { if (filt[k]) params.set(k, filt[k]); else params.delete(k); });
    var qs = params.toString();
    history.replaceState(null, '', location.pathname + (qs ? '?' + qs : '') + location.hash);
  }

  if (search && results) {
    // forget stars on links that have since been deleted - on the dashboard
    // only: it lists every app, another page lists a few
    if (onDashboard) {
      var known = {};
      results.querySelectorAll('.app').forEach(function (t) { known[t.dataset.id] = true; });
      LW.write(LW.read().filter(function (id) { return known[id]; }));
    }

    search.value = params.get('q') || '';
    paintStars();
    apply();
    search.addEventListener('input', apply);
    search.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { search.value = ''; apply(); }
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === '/' && !e.target.closest('input, textarea, select, [contenteditable]')) {
        e.preventDefault(); search.focus();
      }
    });
    // elsewhere Favorites is a plain link to the dashboard's view
    if (onDashboard) favBtn.addEventListener('click', function (e) {
      e.preventDefault();
      favMode = !favMode;
      apply();
      if (favMode) document.getElementById('finder').scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
    document.getElementById('fclear').addEventListener('click', function () {
      FILTERS.forEach(function (k) { filt[k] = ''; });
      favMode = false; search.value = ''; apply();
    });
    FILTERS.forEach(function (k) {
      var sel = picker(k);
      if (sel) sel.addEventListener('change', function () { filt[k] = sel.value; apply(); });
    });
  }

  // The star on each card, on any page with cards. On the dashboard a
  // change also refilters the results (the Favorites view).
  if (document.querySelector('.fav-btn')) {
    if (!(search && results)) paintStars();
    document.addEventListener('click', function (e) {
      var star = e.target.closest('.fav-btn');
      if (!star) return;
      var favs = LW.read(), i = favs.indexOf(star.dataset.fav);
      if (i >= 0) favs.splice(i, 1); else favs.push(star.dataset.fav);
      LW.write(favs);
      paintStars();
      if (search && results) apply();
    });
  }

  // Reload every minute for fresh status, but never while someone is
  // typing a search or has a filter open: reload as soon as they are done.
  var due = false;
  var busy = Array.prototype.slice.call(document.querySelectorAll('#app-search, .finder select'));
  function reloadIfFree() {
    if (busy.indexOf(document.activeElement) >= 0) { due = true; return; }
    location.reload();
  }
  busy.forEach(function (el) { el.addEventListener('blur', function () { if (due) reloadIfFree(); }); });
  setInterval(reloadIfFree, 60000);
})();
