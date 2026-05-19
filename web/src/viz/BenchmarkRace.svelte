<script>
  import { tick } from 'svelte';
  import { num, ms, pct } from '../lib/format.js';

  let { benchmarks } = $props();
  let activeKey = $state(benchmarks[0].key);
  let active = $derived(benchmarks.find((b) => b.key === activeKey) ?? benchmarks[0]);

  // Reset bars to 0 then animate when active changes
  let naiveFill = $state(0);
  let sharedFill = $state(0);
  let lastKey = activeKey;

  $effect(() => {
    if (active.key !== lastKey) {
      naiveFill = 0;
      sharedFill = 0;
      lastKey = active.key;
      tick().then(() => {
        const max = Math.max(active.unique_avg, active.shared_avg) || 1;
        naiveFill = (active.unique_avg / max) * 100;
        sharedFill = (active.shared_avg / max) * 100;
      });
    } else {
      const max = Math.max(active.unique_avg, active.shared_avg) || 1;
      naiveFill = (active.unique_avg / max) * 100;
      sharedFill = (active.shared_avg / max) * 100;
    }
  });

  function successText() {
    if (active.shared_success != null) {
      return `${(active.shared_success * 100).toFixed(0)}%`;
    }
    return '-';
  }
</script>

<div class="race">
  <div class="race-tabs" role="tablist">
    {#each benchmarks as card}
      <button
        class="race-tab {card.key === active.key ? 'is-active' : ''}"
        type="button"
        role="tab"
        onclick={() => activeKey = card.key}
      >
        <span class="tab-title">{card.title}</span>
        <span class="tab-meta">{card.count} prompts / {pct(card.improvement)} cut</span>
      </button>
    {/each}
  </div>

  <div class="race-stage" aria-live="polite">
    <div class="race-head">
      <div>
        <h3>{active.title}</h3>
        <p class="note">{active.note}</p>
      </div>
      <div class="race-improvement">
        <div class="race-improvement-value">{pct(active.improvement)}</div>
        <div class="race-improvement-label">avg latency cut</div>
      </div>
    </div>

    <div class="race-bar">
      <div class="race-bar-head">
        <span class="name"><i class="track-tag naive"></i>Unique prefix (naive)</span>
        <span class="latency">
          <span>{ms(active.unique_avg)}</span>
          <span class="p95">p95 <span>{ms(active.unique_p95)}</span></span>
        </span>
      </div>
      <div class="race-bar-track"><div class="race-bar-fill" style="width: {naiveFill.toFixed(2)}%"></div></div>
    </div>

    <div class="race-bar">
      <div class="race-bar-head">
        <span class="name"><i class="track-tag cached"></i>Shared prefix</span>
        <span class="latency">
          <span>{ms(active.shared_avg)}</span>
          <span class="p95">p95 <span>{ms(active.shared_p95)}</span></span>
        </span>
      </div>
      <div class="race-bar-track"><div class="race-bar-fill cached" style="width: {sharedFill.toFixed(2)}%"></div></div>
    </div>

    <div class="race-extras">
      <div class="race-extra"><span class="v">{active.count}</span><span class="l">prompts</span></div>
      <div class="race-extra"><span class="v">{active.model}</span><span class="l">model</span></div>
      <div class="race-extra"><span class="v">{num(active.shared_tps, 1)}</span><span class="l">shared tokens/s</span></div>
      <div class="race-extra"><span class="v">{successText()}</span><span class="l">success rate</span></div>
    </div>
  </div>
</div>
