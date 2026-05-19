<script>
  import { onMount } from 'svelte';

  let { rows = [] } = $props();

  let bars = $state([]);
  let minLabel = $state('');
  let maxLabel = $state('');

  function compute() {
    const turns = rows.map((r) => parseInt(r.turn_count, 10) || 0).filter((v) => v > 0);
    if (!turns.length) {
      bars = [];
      return;
    }
    const min = Math.min(...turns);
    const max = Math.max(...turns);
    const binCount = 22;
    const span = Math.max(1, max - min);
    const binSize = Math.ceil(span / binCount);
    const counts = new Array(binCount).fill(0);
    turns.forEach((v) => {
      const idx = Math.min(binCount - 1, Math.floor((v - min) / binSize));
      counts[idx]++;
    });
    const maxCount = Math.max(...counts);
    bars = counts.map((c, i) => ({
      count: c,
      heightPct: (c / maxCount) * 100,
      lo: min + i * binSize,
      hi: min + (i + 1) * binSize,
    }));
    minLabel = `${min} turns`;
    maxLabel = `${max} turns`;
  }

  $effect(() => {
    rows; // re-run when rows reference changes
    compute();
  });
</script>

<div class="oh-distribution">
  <h3>Turn-count distribution / {rows.length} public OpenHands trajectories</h3>
  <div class="histogram">
    {#each bars as bar, i}
      <div class="histogram-bar" style="height: {bar.heightPct}%; transition-delay: {(i * 0.018).toFixed(2)}s">
        <span class="tip">{bar.count} runs / {bar.lo}-{bar.hi} turns</span>
      </div>
    {/each}
  </div>
  <div class="histogram-axis">
    <span>{minLabel}</span>
    <span>turn count -&gt;</span>
    <span>{maxLabel}</span>
  </div>
</div>

<style>
  .histogram-bar {
    transition: height 0.8s cubic-bezier(0.2, 0.9, 0.3, 1);
  }
</style>
