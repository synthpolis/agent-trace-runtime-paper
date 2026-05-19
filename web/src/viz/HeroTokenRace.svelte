<script>
  import { onMount, onDestroy } from 'svelte';
  import { pct } from '../lib/format.js';

  let { naiveMs = 644, sharedMs = 198, improvement = 69.33, totalTokens = 48 } = $props();

  let naiveTokens = $state(Array(totalTokens).fill('idle'));
  let cachedTokens = $state(Array(totalTokens).fill('idle'));
  let naiveDisplay = $state(0);
  let sharedDisplay = $state(0);
  let clockDisplay = $state('00.00s');
  let raf = null;
  let start = null;
  let timer = null;

  const prefixCount = Math.round(totalTokens * 0.72);
  const wallMs = 3600;
  const cachedWall = wallMs * (sharedMs / naiveMs);

  function tick(ts) {
    if (start === null) start = ts;
    const elapsed = ts - start;
    const clockSec = (elapsed / wallMs) * naiveMs;
    clockDisplay = (clockSec / 1000).toFixed(2) + 's';

    // naive
    const naiveFilled = Math.min(totalTokens, Math.floor(elapsed / (wallMs / totalTokens)));
    naiveDisplay = Math.min(naiveMs, (elapsed / wallMs) * naiveMs);
    naiveTokens = naiveTokens.map((s, i) => i < naiveFilled ? 'processed-naive' : s);

    // cached
    if (elapsed >= 200 && elapsed < 600) {
      const progress = (elapsed - 200) / 400;
      const ix = Math.floor(prefixCount * progress);
      cachedTokens = cachedTokens.map((s, i) => i <= ix ? 'cache-skip' : s);
    } else if (elapsed >= 600) {
      const freshElapsed = elapsed - 600;
      const freshWallMs = cachedWall - 600;
      const freshCount = totalTokens - prefixCount;
      const freshFilled = Math.min(freshCount, Math.floor((freshElapsed / freshWallMs) * freshCount));
      cachedTokens = cachedTokens.map((s, i) => {
        if (i < prefixCount) return 'cache-skip';
        const fi = i - prefixCount;
        if (fi < freshFilled) return 'processed-cached';
        return s;
      });
      sharedDisplay = Math.min(sharedMs, (elapsed / cachedWall) * sharedMs);
    }

    if (elapsed >= wallMs) {
      naiveDisplay = naiveMs;
      sharedDisplay = sharedMs;
      clockDisplay = (naiveMs / 1000).toFixed(2) + 's';
      timer = setTimeout(() => {
        start = null;
        naiveTokens = Array(totalTokens).fill('idle');
        cachedTokens = Array(totalTokens).fill('idle');
        raf = requestAnimationFrame(tick);
      }, 2200);
      return;
    }
    raf = requestAnimationFrame(tick);
  }

  onMount(() => {
    raf = requestAnimationFrame(tick);
  });

  onDestroy(() => {
    if (raf) cancelAnimationFrame(raf);
    if (timer) clearTimeout(timer);
  });
</script>

<div class="hero-viz">
  <div class="hero-viz-head">
    <span>Public SWE-bench Verified / Qwen3-4B / vLLM</span>
    <span class="scrubber">{clockDisplay}</span>
  </div>

  <div class="hero-viz-track">
    <div class="track-label">
      <span class="name"><i class="track-tag naive"></i>Naive serving</span>
      <span class="ms">{naiveDisplay.toFixed(0)} ms</span>
    </div>
    <div class="token-strip" data-track="naive">
      {#each naiveTokens as state}
        <span class="token {state === 'idle' ? '' : state}"></span>
      {/each}
    </div>
  </div>

  <div class="hero-viz-track">
    <div class="track-label">
      <span class="name"><i class="track-tag cached"></i>Prefix-shared serving</span>
      <span class="ms">{sharedDisplay.toFixed(0)} ms</span>
    </div>
    <div class="token-strip" data-track="cached">
      {#each cachedTokens as state}
        <span class="token {state === 'idle' ? '' : state}"></span>
      {/each}
    </div>
  </div>

  <div class="viz-caption">
    Both tracks process the same SWE-bench prompt. The cached path reuses the stable preamble across requests in the run, so its prefill collapses. Average latency drop measured on 20 public tasks: <span class="gain">{pct(improvement)}</span> at p95 too.
  </div>
</div>
