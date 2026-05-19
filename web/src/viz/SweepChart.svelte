<script>
  import { onMount, onDestroy } from 'svelte';

  let { rows = [] } = $props();
  let host;
  let resizeObserver;
  let mounted = false;

  function draw() {
    if (!host || !rows.length) return;
    const W = host.clientWidth || 800;
    const H = host.clientHeight || 320;
    const pad = { t: 20, r: 28, b: 36, l: 56 };
    const innerW = W - pad.l - pad.r;
    const innerH = H - pad.t - pad.b;

    const xs = rows.map((r) => r.context_repeat);
    const xMin = Math.min(...xs);
    const xMax = Math.max(...xs);
    const xScale = (v) => pad.l + ((Math.log2(v) - Math.log2(xMin)) / (Math.log2(xMax) - Math.log2(xMin))) * innerW;

    const allY = rows.flatMap((r) => [r.unique_avg_latency_ms, r.shared_avg_latency_ms]);
    const yMin = Math.min(...allY) * 0.9;
    const yMax = Math.max(...allY) * 1.05;
    const yScale = (v) => pad.t + (1 - (v - yMin) / (yMax - yMin)) * innerH;

    const naivePts = rows.map((r) => [xScale(r.context_repeat), yScale(r.unique_avg_latency_ms)]);
    const sharedPts = rows.map((r) => [xScale(r.context_repeat), yScale(r.shared_avg_latency_ms)]);

    const NS = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
    svg.setAttribute('preserveAspectRatio', 'none');
    svg.setAttribute('width', W);
    svg.setAttribute('height', H);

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

    rows.forEach((r) => {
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

    const gapPath = document.createElementNS(NS, 'path');
    const gapD =
      'M ' + naivePts.map((p) => p.join(',')).join(' L ') +
      ' L ' + sharedPts.slice().reverse().map((p) => p.join(',')).join(' L ') + ' Z';
    gapPath.setAttribute('d', gapD);
    gapPath.setAttribute('fill', 'rgba(97, 249, 164, 0.08)');
    gapPath.setAttribute('stroke', 'none');
    svg.appendChild(gapPath);

    function appendLine(pts, color) {
      const path = document.createElementNS(NS, 'path');
      const d = 'M ' + pts.map((p) => p.join(',')).join(' L ');
      path.setAttribute('d', d);
      path.setAttribute('fill', 'none');
      path.setAttribute('stroke', color);
      path.setAttribute('stroke-width', '2');
      path.setAttribute('stroke-linecap', 'round');
      path.setAttribute('stroke-linejoin', 'round');
      svg.appendChild(path);
      const len = path.getTotalLength?.() ?? 1000;
      path.style.strokeDasharray = len;
      path.style.strokeDashoffset = len;
      path.style.transition = 'stroke-dashoffset 1.4s cubic-bezier(0.4, 0, 0.2, 1)';
      requestAnimationFrame(() => {
        path.style.strokeDashoffset = '0';
      });
    }

    appendLine(naivePts, '#ff7e8a');
    appendLine(sharedPts, '#61f9a4');

    naivePts.forEach((p) => {
      const c = document.createElementNS(NS, 'circle');
      c.setAttribute('cx', p[0]);
      c.setAttribute('cy', p[1]);
      c.setAttribute('r', '3.5');
      c.setAttribute('fill', '#07080a');
      c.setAttribute('stroke', '#ff7e8a');
      c.setAttribute('stroke-width', '2');
      svg.appendChild(c);
    });
    sharedPts.forEach((p) => {
      const c = document.createElementNS(NS, 'circle');
      c.setAttribute('cx', p[0]);
      c.setAttribute('cy', p[1]);
      c.setAttribute('r', '3.5');
      c.setAttribute('fill', '#07080a');
      c.setAttribute('stroke', '#61f9a4');
      c.setAttribute('stroke-width', '2');
      svg.appendChild(c);
    });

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

  onMount(() => {
    mounted = true;
    draw();
    let pending;
    resizeObserver = new ResizeObserver(() => {
      clearTimeout(pending);
      pending = setTimeout(draw, 150);
    });
    resizeObserver.observe(host);
  });

  onDestroy(() => {
    if (resizeObserver) resizeObserver.disconnect();
  });
</script>

<div class="sweep-chart" bind:this={host}></div>
