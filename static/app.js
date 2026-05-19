/* Agent Trace Runtime / interactive paper / vanilla JS
 * Sets up: hero token race, benchmark race tabs, prefix-sweep chart, OH histogram,
 * router slider readouts and cache toggles, workload bar fills, generic on-mount hooks.
 */

(() => {
  'use strict';

  /* ----------------------------- HERO TOKEN ANIMATION ------------------------ */

  function buildTokenStrip(el, count) {
    el.innerHTML = '';
    for (let i = 0; i < count; i++) {
      const t = document.createElement('span');
      t.className = 'token';
      el.appendChild(t);
    }
    return Array.from(el.children);
  }

  function animateHero() {
    const host = document.getElementById('hero-viz');
    if (!host) return;
    const naiveMs = parseFloat(host.dataset.naiveMs || '600');
    const sharedMs = parseFloat(host.dataset.sharedMs || '200');
    const total = parseInt(host.dataset.tokens || '48', 10);
    // prefix portion = 70% of tokens are stable preamble (the cacheable part)
    const prefixCount = Math.round(total * 0.72);

    const naive = document.getElementById('hero-track-naive');
    const cached = document.getElementById('hero-track-cached');
    const naiveMsEl = document.getElementById('hero-naive-ms');
    const sharedMsEl = document.getElementById('hero-shared-ms');
    const clockEl = document.getElementById('hero-viz-clock');

    if (!naive || !cached) return;
    const naiveTokens = buildTokenStrip(naive, total);
    const cachedTokens = buildTokenStrip(cached, total);

    // Total wall-clock for animation = 3.6s. Naive completes at the end. Cached completes earlier proportional to ms ratio.
    const wallMs = 3600;
    const naivePerToken = wallMs / total;
    const cachedTotalRatio = sharedMs / naiveMs;
    const cachedWall = wallMs * cachedTotalRatio;

    let start = null;
    let lastFrame = -1;

    function frame(ts) {
      if (start === null) start = ts;
      const elapsed = ts - start;
      const clockMs = (elapsed / wallMs) * naiveMs;
      if (clockEl) clockEl.textContent = (clockMs / 1000).toFixed(2) + 's';

      // naive: light up tokens one at a time
      const naiveFilled = Math.min(total, Math.floor(elapsed / naivePerToken));
      for (let i = 0; i < naiveFilled; i++) {
        if (!naiveTokens[i].classList.contains('processed-naive')) {
          naiveTokens[i].classList.add('processed-naive');
        }
      }
      if (naiveMsEl) {
        naiveMsEl.textContent = Math.min(naiveMs, (elapsed / wallMs) * naiveMs).toFixed(0) + ' ms';
      }

      // cached: prefix tokens instant-fill (cache hit), then fresh tokens light up
      if (elapsed < 200) {
        // pause
      } else if (elapsed < 600) {
        // mark all prefix tokens as cache-skip with stagger
        const progress = (elapsed - 200) / 400;
        const ix = Math.floor(prefixCount * progress);
        for (let i = 0; i <= ix; i++) {
          if (!cachedTokens[i].classList.contains('cache-skip')) {
            cachedTokens[i].classList.add('cache-skip');
          }
        }
      } else {
        // mark all prefix tokens cached, light up fresh tokens linearly
        for (let i = 0; i < prefixCount; i++) {
          if (!cachedTokens[i].classList.contains('cache-skip')) {
            cachedTokens[i].classList.add('cache-skip');
          }
        }
        const freshElapsed = elapsed - 600;
        const freshWallMs = cachedWall - 600;
        const freshCount = total - prefixCount;
        const freshFilled = Math.min(freshCount, Math.floor((freshElapsed / freshWallMs) * freshCount));
        for (let i = 0; i < freshFilled; i++) {
          const idx = prefixCount + i;
          if (idx < total && !cachedTokens[idx].classList.contains('processed-cached')) {
            cachedTokens[idx].classList.add('processed-cached');
          }
        }
        if (sharedMsEl) {
          const sharedMsNow = Math.min(sharedMs, (elapsed / cachedWall) * sharedMs);
          sharedMsEl.textContent = sharedMsNow.toFixed(0) + ' ms';
        }
      }

      if (elapsed >= wallMs) {
        // finalize
        if (naiveMsEl) naiveMsEl.textContent = naiveMs.toFixed(0) + ' ms';
        if (sharedMsEl) sharedMsEl.textContent = sharedMs.toFixed(0) + ' ms';
        if (clockEl) clockEl.textContent = (naiveMs / 1000).toFixed(2) + 's';
        // start a loop after a beat
        setTimeout(() => {
          start = null;
          requestAnimationFrame(frame);
        }, 2200);
        return;
      }
      requestAnimationFrame(frame);
    }

    requestAnimationFrame(frame);
  }

  /* ----------------------------- WORKLOAD BARS ----------------------------- */

  function fillBarlets(scope) {
    scope.querySelectorAll('.barlet-fill[data-pct]').forEach((el) => {
      requestAnimationFrame(() => {
        el.style.width = el.dataset.pct + '%';
      });
    });
    scope.querySelectorAll('.bar-mini-fill[data-pct]').forEach((el) => {
      requestAnimationFrame(() => {
        el.style.width = el.dataset.pct + '%';
      });
    });
  }

  /* ----------------------------- BENCHMARK RACE ----------------------------- */

  function activateRaceTab(btn) {
    document.querySelectorAll('.race-tab').forEach((t) => t.classList.remove('is-active'));
    btn.classList.add('is-active');

    const d = btn.dataset;
    const naiveMs = parseFloat(d.unique);
    const sharedMs = parseFloat(d.shared);

    const setText = (id, value) => {
      const el = document.getElementById(id);
      if (el) el.textContent = value;
    };

    setText('race-title', d.title);
    setText('race-note', d.note);
    setText('race-improvement', (parseFloat(d.improvement) || 0).toFixed(2) + '%');
    setText('race-naive-ms', naiveMs.toFixed(0) + ' ms');
    setText('race-shared-ms', sharedMs.toFixed(0) + ' ms');
    setText('race-naive-p95', parseFloat(d.uniqueP95).toFixed(0) + ' ms');
    setText('race-shared-p95', parseFloat(d.sharedP95).toFixed(0) + ' ms');
    setText('race-count', d.count);
    setText('race-model', d.model);
    setText('race-tps', parseFloat(d.sharedTps).toFixed(1));

    const successEl = document.getElementById('race-success');
    if (successEl) {
      if (d.sharedSuccess && d.sharedSuccess !== '') {
        successEl.textContent = (parseFloat(d.sharedSuccess) * 100).toFixed(0) + '%';
      } else {
        successEl.textContent = '-';
      }
    }

    // reset bars to 0 then fill
    const naiveBar = document.getElementById('race-fill-naive');
    const sharedBar = document.getElementById('race-fill-shared');
    if (!naiveBar || !sharedBar) return;

    naiveBar.style.transition = 'none';
    sharedBar.style.transition = 'none';
    naiveBar.style.width = '0%';
    sharedBar.style.width = '0%';

    // force reflow
    void naiveBar.offsetWidth;

    naiveBar.style.transition = 'width 1.4s cubic-bezier(0.2, 0.9, 0.3, 1)';
    sharedBar.style.transition = 'width 1.4s cubic-bezier(0.2, 0.9, 0.3, 1)';

    requestAnimationFrame(() => {
      const max = Math.max(naiveMs, sharedMs);
      naiveBar.style.width = ((naiveMs / max) * 100).toFixed(2) + '%';
      sharedBar.style.width = ((sharedMs / max) * 100).toFixed(2) + '%';
    });
  }

  function initRace(scope) {
    const tabs = scope.querySelectorAll('[data-race]');
    if (!tabs.length) return;
    tabs.forEach((t) => t.addEventListener('click', () => activateRaceTab(t)));
    // activate first
    activateRaceTab(tabs[0]);
  }

  /* ----------------------------- SWEEP CHART ----------------------------- */

  function drawSweep(scope) {
    const host = scope.querySelector('#sweep-chart');
    if (!host) return;
    let rows;
    try { rows = JSON.parse(host.dataset.rows || '[]'); } catch (e) { rows = []; }
    if (!rows.length) return;

    const W = host.clientWidth || 800;
    const H = host.clientHeight || 320;
    const pad = { t: 20, r: 28, b: 36, l: 56 };
    const innerW = W - pad.l - pad.r;
    const innerH = H - pad.t - pad.b;

    const xs = rows.map(r => r.context_repeat);
    const xMin = Math.min(...xs);
    const xMax = Math.max(...xs);
    const xScale = (v) => pad.l + ((Math.log2(v) - Math.log2(xMin)) / (Math.log2(xMax) - Math.log2(xMin))) * innerW;

    const allY = rows.flatMap(r => [r.unique_avg_latency_ms, r.shared_avg_latency_ms]);
    const yMin = Math.min(...allY) * 0.9;
    const yMax = Math.max(...allY) * 1.05;
    const yScale = (v) => pad.t + (1 - (v - yMin) / (yMax - yMin)) * innerH;

    const naivePts = rows.map(r => [xScale(r.context_repeat), yScale(r.unique_avg_latency_ms)]);
    const sharedPts = rows.map(r => [xScale(r.context_repeat), yScale(r.shared_avg_latency_ms)]);

    const NS = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    svg.setAttribute('preserveAspectRatio', 'none');
    svg.setAttribute('width', W);
    svg.setAttribute('height', H);

    // gridlines
    for (let i = 0; i <= 4; i++) {
      const y = pad.t + (innerH * i) / 4;
      const yVal = yMax - (i / 4) * (yMax - yMin);
      const line = document.createElementNS(NS, 'line');
      line.setAttribute('x1', pad.l);
      line.setAttribute('x2', W - pad.r);
      line.setAttribute('y1', y);
      line.setAttribute('y2', y);
      line.setAttribute('stroke', '#22262c');
      line.setAttribute('stroke-dasharray', '2 4');
      svg.appendChild(line);

      const label = document.createElementNS(NS, 'text');
      label.setAttribute('x', pad.l - 10);
      label.setAttribute('y', y + 4);
      label.setAttribute('text-anchor', 'end');
      label.setAttribute('font-family', 'JetBrains Mono, monospace');
      label.setAttribute('font-size', '10');
      label.setAttribute('fill', '#5b5e64');
      label.textContent = yVal.toFixed(0) + ' ms';
      svg.appendChild(label);
    }

    // x-axis labels
    rows.forEach(r => {
      const x = xScale(r.context_repeat);
      const text = document.createElementNS(NS, 'text');
      text.setAttribute('x', x);
      text.setAttribute('y', H - pad.b + 22);
      text.setAttribute('text-anchor', 'middle');
      text.setAttribute('font-family', 'JetBrains Mono, monospace');
      text.setAttribute('font-size', '10');
      text.setAttribute('fill', '#5b5e64');
      text.textContent = 'x' + r.context_repeat;
      svg.appendChild(text);
    });

    // x-axis title
    const xTitle = document.createElementNS(NS, 'text');
    xTitle.setAttribute('x', pad.l + innerW / 2);
    xTitle.setAttribute('y', H - 6);
    xTitle.setAttribute('text-anchor', 'middle');
    xTitle.setAttribute('font-family', 'JetBrains Mono, monospace');
    xTitle.setAttribute('font-size', '10');
    xTitle.setAttribute('letter-spacing', '0.12em');
    xTitle.setAttribute('fill', '#82858b');
    xTitle.textContent = 'CONTEXT REPEAT FACTOR';
    svg.appendChild(xTitle);

    // gap area
    const gapPath = document.createElementNS(NS, 'path');
    const gapD =
      'M ' + naivePts.map(p => p.join(',')).join(' L ') +
      ' L ' + sharedPts.slice().reverse().map(p => p.join(',')).join(' L ') + ' Z';
    gapPath.setAttribute('d', gapD);
    gapPath.setAttribute('fill', 'rgba(97, 249, 164, 0.08)');
    gapPath.setAttribute('stroke', 'none');
    svg.appendChild(gapPath);

    function appendLine(pts, color, dash) {
      const path = document.createElementNS(NS, 'path');
      const d = 'M ' + pts.map(p => p.join(',')).join(' L ');
      path.setAttribute('d', d);
      path.setAttribute('fill', 'none');
      path.setAttribute('stroke', color);
      path.setAttribute('stroke-width', '2');
      path.setAttribute('stroke-linecap', 'round');
      path.setAttribute('stroke-linejoin', 'round');
      if (dash) path.setAttribute('stroke-dasharray', dash);

      const len = path.getTotalLength ? path.getTotalLength() : 1000;
      path.style.strokeDasharray = len;
      path.style.strokeDashoffset = len;
      path.style.transition = 'stroke-dashoffset 1.4s cubic-bezier(0.4, 0, 0.2, 1)';
      svg.appendChild(path);
      requestAnimationFrame(() => {
        path.style.strokeDashoffset = '0';
      });
      return path;
    }

    appendLine(naivePts, '#ff7e8a');
    appendLine(sharedPts, '#61f9a4');

    // dots
    naivePts.forEach((p, i) => {
      const c = document.createElementNS(NS, 'circle');
      c.setAttribute('cx', p[0]);
      c.setAttribute('cy', p[1]);
      c.setAttribute('r', '3.5');
      c.setAttribute('fill', '#07080a');
      c.setAttribute('stroke', '#ff7e8a');
      c.setAttribute('stroke-width', '2');
      svg.appendChild(c);
    });
    sharedPts.forEach((p, i) => {
      const c = document.createElementNS(NS, 'circle');
      c.setAttribute('cx', p[0]);
      c.setAttribute('cy', p[1]);
      c.setAttribute('r', '3.5');
      c.setAttribute('fill', '#07080a');
      c.setAttribute('stroke', '#61f9a4');
      c.setAttribute('stroke-width', '2');
      svg.appendChild(c);
    });

    // gain labels at each x
    rows.forEach((r, i) => {
      const x = xScale(r.context_repeat);
      const y = (yScale(r.unique_avg_latency_ms) + yScale(r.shared_avg_latency_ms)) / 2;
      const isLast = i === rows.length - 1;
      const t = document.createElementNS(NS, 'text');
      t.setAttribute('x', x + (isLast ? -8 : 8));
      t.setAttribute('y', y + 3);
      t.setAttribute('text-anchor', isLast ? 'end' : 'start');
      t.setAttribute('font-family', 'JetBrains Mono, monospace');
      t.setAttribute('font-size', '11');
      t.setAttribute('fill', '#61f9a4');
      t.setAttribute('font-weight', '600');
      t.textContent = (r.shared_prefix_improvement_pct || 0).toFixed(1) + '%';
      t.style.opacity = '0';
      t.style.transition = 'opacity 0.4s ease ' + (1.2 + i * 0.08) + 's';
      svg.appendChild(t);
      requestAnimationFrame(() => { t.style.opacity = '1'; });
    });

    host.innerHTML = '';
    host.appendChild(svg);
  }

  /* ----------------------------- OPENHANDS HISTOGRAM ----------------------------- */

  function drawHistogram(scope) {
    const host = scope.querySelector('#oh-histogram');
    if (!host) return;
    let rows;
    try { rows = JSON.parse(host.dataset.rows || '[]'); } catch (e) { rows = []; }
    if (!rows.length) return;

    const turns = rows.map(r => parseInt(r.turn_count, 10) || 0).filter(v => v > 0);
    const min = Math.min(...turns);
    const max = Math.max(...turns);
    const bins = 22;
    const span = Math.max(1, max - min);
    const binSize = Math.ceil(span / bins);
    const counts = new Array(bins).fill(0);
    turns.forEach(v => {
      const idx = Math.min(bins - 1, Math.floor((v - min) / binSize));
      counts[idx]++;
    });
    const maxCount = Math.max(...counts);

    const minEl = document.getElementById('oh-axis-min');
    const maxEl = document.getElementById('oh-axis-max');
    if (minEl) minEl.textContent = `${min} turns`;
    if (maxEl) maxEl.textContent = `${max} turns`;

    host.innerHTML = '';
    counts.forEach((c, i) => {
      const bar = document.createElement('div');
      bar.className = 'histogram-bar';
      bar.style.height = '0%';
      bar.style.transition = 'height 0.8s cubic-bezier(0.2, 0.9, 0.3, 1) ' + (i * 0.018) + 's';

      const tip = document.createElement('span');
      tip.className = 'tip';
      const lo = min + i * binSize;
      const hi = min + (i + 1) * binSize;
      tip.textContent = `${c} runs / ${lo}-${hi} turns`;
      bar.appendChild(tip);

      host.appendChild(bar);
      requestAnimationFrame(() => {
        bar.style.height = ((c / maxCount) * 100).toFixed(1) + '%';
      });
    });
  }

  /* ----------------------------- ROUTER SLIDER READOUTS ----------------------------- */

  function initRouter(scope) {
    const ranges = scope.querySelectorAll('input[type="range"][data-display]');
    ranges.forEach(input => {
      const display = document.getElementById(input.dataset.display);
      if (!display) return;
      const format = (v) => {
        if (input.dataset.fmt === 'comma') return Number(v).toLocaleString('en-US');
        return v;
      };
      const update = () => display.textContent = format(input.value);
      input.addEventListener('input', update);
      update();
    });

    const toggles = scope.querySelectorAll('.toggle[data-cache]');
    toggles.forEach(t => {
      t.addEventListener('click', () => {
        toggles.forEach(o => o.classList.remove('is-active'));
        t.classList.add('is-active');
        const hidden = scope.querySelector('#rt-cache');
        const lbl = scope.querySelector('#val-cache');
        if (hidden) hidden.value = t.dataset.cache;
        if (lbl) lbl.textContent = t.dataset.cache;
        // trigger htmx form submission
        const form = t.closest('form');
        if (form) form.dispatchEvent(new Event('change', { bubbles: true }));
      });
    });
  }

  /* ----------------------------- FILTER CHIPS (outcome) ----------------------------- */

  function initOutcomeChips(scope) {
    scope.querySelectorAll('.chip-group').forEach(group => {
      const inputs = group.querySelectorAll('input[type="radio"]');
      const update = () => {
        group.querySelectorAll('.chip').forEach(c => c.classList.remove('is-active'));
        inputs.forEach(inp => {
          if (inp.checked) inp.closest('.chip').classList.add('is-active');
        });
      };
      inputs.forEach(inp => {
        inp.addEventListener('change', update);
        inp.closest('.chip').addEventListener('click', (e) => {
          if (e.target === inp) return;
          inp.checked = true;
          inp.dispatchEvent(new Event('change', { bubbles: true }));
        });
      });
      update();
    });
  }

  /* ----------------------------- POLICY DETAIL BAR ANIMATION --------------- */

  function animatePolicyRows(scope) {
    const fills = scope.querySelectorAll('.policy-row .track-fill[style*="width"]');
    fills.forEach(f => {
      const target = f.style.width;
      f.style.width = '0%';
      requestAnimationFrame(() => { f.style.width = target; });
    });
  }

  /* ----------------------------- NAVIGATION HIGHLIGHTING -------------------- */

  function updateNavFromUrl(path) {
    const section = (path.split('/partials/')[1] || 'overview').split('?')[0];
    document.querySelectorAll('.nav-link').forEach(btn => {
      btn.classList.toggle('is-active', btn.dataset.section === section);
    });
  }

  /* ----------------------------- AMBIENT TOKEN STREAM ---------------------- */

  function initAmbient() {
    // light decoration on the topbar
    // no-op for now; reserved for future
  }

  /* ----------------------------- MOUNT HOOKS ---------------------- */

  function mount(scope) {
    fillBarlets(scope);
    animateHero();
    initRace(scope);
    drawSweep(scope);
    drawHistogram(scope);
    initRouter(scope);
    initOutcomeChips(scope);
    animatePolicyRows(scope);
  }

  document.addEventListener('DOMContentLoaded', () => {
    mount(document);
    initAmbient();
  });

  document.body.addEventListener('htmx:afterSwap', (event) => {
    const target = event.detail.target;
    if (target.id === 'stage') {
      const path = event.detail.xhr?.responseURL || '';
      updateNavFromUrl(path);
    }
    mount(target);
  });

  // redraw sweep chart on resize
  let resizeTimer;
  window.addEventListener('resize', () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      drawSweep(document);
    }, 200);
  });
})();
