<script>
  import { publicReport, modelCards } from '../lib/data.js';
  import { num, ms, pct } from '../lib/format.js';
  import BenchmarkRace from '../viz/BenchmarkRace.svelte';
  import SweepChart from '../viz/SweepChart.svelte';

  const benchmarks = publicReport.benchmarks;
  const policies = publicReport.policy_summary;
  const policyEntries = Object.entries(policies);
  const bestPolicy = policyEntries.slice().sort((a, b) => a[1].avg_latency_ms - b[1].avg_latency_ms)[0]?.[0];
  const maxLatency = Math.max(1, ...policyEntries.map(([, v]) => v.avg_latency_ms));
  const sweep = publicReport.sweep;
  const models = modelCards();

  const policyNotes = {
    'naive': 'Process every token, every turn. The baseline.',
    'exact-prefix-cache': 'Reuse compute when the prefix hash is in cache. Conservative.',
    'prefix-aware-routing': 'Route prefix-warm requests to a warm worker. Best for repeated state.',
    'prompt-compaction': 'Structured shrink of long prose before prefill. Best for long context.',
    'max-token-prediction': 'Trim padded decode budgets. Best for tool-loops and balanced traces.',
    'policy-model': 'Switch strategy per trace shape. Beats every single-policy baseline.',
  };
</script>

<section class="section section-hero">
  <div class="section-inner" style="padding-top: 0;">
    <p class="eyebrow">Section 02 / Results</p>
    <h1 class="display" style="margin-top: 18px;">The same shape, <em class="italic">measured six times</em>.</h1>
    <p class="lede" style="margin-top: 28px;">
      Independent serving stacks (vLLM, SGLang), independent model sizes (4B, 8B), independent task families (generated apps, public SWE-bench Verified), and a success-controlled run. All show the same shape: shared prefix collapses prefill latency.
    </p>
  </div>
</section>

<section class="section">
  <div class="section-inner">
    <div class="section-head">
      <p class="eyebrow">Latency race / pick a benchmark</p>
      <h2>Each bar is the average latency over the run.</h2>
    </div>
    <BenchmarkRace {benchmarks} />
  </div>
</section>

<section class="section">
  <div class="section-inner">
    <div class="section-head">
      <p class="eyebrow">Prefix-length sweep</p>
      <h2>The cache advantage <em class="italic">only shows up</em> with long state.</h2>
    </div>

    <div class="sweep">
      <SweepChart rows={sweep} />

      <div class="sweep-legend">
        <span class="legend-key"><i class="legend-dot naive"></i>Unique-prefix avg latency</span>
        <span class="legend-key"><i class="legend-dot cached"></i>Shared-prefix avg latency</span>
        <span class="legend-key"><i class="legend-dot gap"></i>Cache wins this gap</span>
      </div>

      <div class="sweep-readout">
        {#each sweep as row}
          <div class="sweep-readout-col">
            <span class="repeat">x{row.context_repeat} repeat</span>
            <span class="gain">{pct(row.shared_prefix_improvement_pct)}</span>
            <span class="ms">{ms(row.unique_avg_latency_ms)} -&gt; {ms(row.shared_avg_latency_ms)}</span>
          </div>
        {/each}
      </div>
    </div>

    <div class="callout" style="margin-top: 24px;">
      <strong>Read this carefully.</strong> Short prompts do not justify elaborate runtime policy. A single-repeat context shows only 5.32% improvement, basically noise. By the time the same context has been seen sixteen times, naive serving is 26.9% slower. <em class="italic">Agent workloads are only interesting because state accumulates.</em>
    </div>
  </div>
</section>

<section class="section">
  <div class="section-inner">
    <div class="section-head">
      <p class="eyebrow">Replay surface / 6 policies x 720 traces</p>
      <h2>Policy cards: where each strategy actually wins.</h2>
    </div>

    <div class="policy-gallery">
      {#each policyEntries as [name, p]}
        <div class="policy-card {name === bestPolicy ? 'is-best' : ''}">
          <span class="name">{name}</span>
          <div class="latency">{num(p.avg_latency_ms)}<span class="unit">ms</span></div>
          <div class="meta">
            <span class="ttft">ttft {num(p.avg_ttft_ms)} ms</span>
            <span>cache hit {pct(p.cache_hit_rate, true)}</span>
            <span>${p.cost_per_1k_tasks_usd} / 1k tasks</span>
            <span>p95 {num(p.p95_latency_ms)} ms</span>
          </div>
          <div class="bar-mini"><div class="bar-mini-fill" style="width: {(p.avg_latency_ms / maxLatency * 100).toFixed(1)}%"></div></div>
          <div class="note">{policyNotes[name] ?? ''}</div>
        </div>
      {/each}
    </div>
  </div>
</section>

<section class="section">
  <div class="section-inner">
    <div class="section-head">
      <p class="eyebrow">Model lab</p>
      <h2>What worked, <em class="italic">what didn't</em>, and what shipped.</h2>
    </div>

    <div class="appendix-grid">
      {#each models as m}
        <div class="appendix-table">
          <h3>{m.name}</h3>
          <div style="padding: 22px;">
            <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 16px;">
              {#if m.before != null}
                <div>
                  <div style="font-family: var(--font-mono); font-size: 10px; letter-spacing: 0.1em; text-transform: uppercase; color: var(--text-3); margin-bottom: 4px;">Before</div>
                  <div style="font-family: var(--font-display); font-size: 24px; color: var(--text);">{pct(m.before, true)}</div>
                </div>
              {/if}
              {#if m.after != null}
                <div>
                  <div style="font-family: var(--font-mono); font-size: 10px; letter-spacing: 0.1em; text-transform: uppercase; color: var(--text-3); margin-bottom: 4px;">After</div>
                  <div style="font-family: var(--font-display); font-size: 24px; color: var(--phos);">{pct(m.after, true)}</div>
                </div>
              {/if}
              {#if m.macro_f1}
                <div>
                  <div style="font-family: var(--font-mono); font-size: 10px; letter-spacing: 0.1em; text-transform: uppercase; color: var(--text-3); margin-bottom: 4px;">Macro-F1</div>
                  <div style="font-family: var(--font-display); font-size: 24px; color: var(--text);">{num(m.macro_f1, 3)}</div>
                </div>
              {/if}
            </div>
            <div style="font-family: var(--font-mono); font-size: 11px; color: var(--text-3); margin-bottom: 12px; letter-spacing: 0.04em;">
              {m.rows} &middot; <span style="color: {m.status === 'practical router' ? 'var(--phos)' : m.status === 'negative result' ? 'var(--rose)' : 'var(--amber)'};">{m.status}</span>
            </div>
            <div style="font-size: 13px; color: var(--text-1); line-height: 1.55;">{m.note}</div>
          </div>
        </div>
      {/each}
    </div>
  </div>
</section>
