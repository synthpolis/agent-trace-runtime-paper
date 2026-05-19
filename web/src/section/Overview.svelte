<script>
  import { publicReport, workloadStat, inventory } from '../lib/data.js';
  import { num, ms, pct } from '../lib/format.js';
  import HeroTokenRace from '../viz/HeroTokenRace.svelte';

  let { onNavigate = () => {} } = $props();
  const hero = publicReport.hero;
  const oh = publicReport.openhands_summary;
  const cls = publicReport.classifier;
  const inv = inventory;
  const workloads = workloadStat();
  const maxGain = Math.max(1, ...workloads.map((w) => w.avg_gain));
</script>

<section class="hero">
  <div class="hero-grid">
    <div>
      <div class="hero-meta">
        <span><i class="live-dot"></i>Live artifact</span>
        <span class="sep"></span>
        <span>Qwen3-4B-AWQ / Qwen3-8B-AWQ</span>
        <span class="sep"></span>
        <span>1 x RTX 3090 / 24 GB</span>
        <span class="sep"></span>
        <span>vLLM 0.21.0 / SGLang 0.5.9</span>
      </div>
      <h1 class="display hero-title">
        Agent traces are <em>not chat</em>.
      </h1>
      <p class="hero-dek">
        Agent inference repeatedly resends stable context, tool contracts, repo facts, failed diffs, and follow-up plans. The serving problem is no longer single-turn generation. It is <span class="italic">runtime policy control over a stream of correlated requests</span>.
      </p>
      <div class="hero-actions">
        <button class="btn btn-primary btn-arrow" type="button" onclick={() => onNavigate('results')}>See the result</button>
        <button class="btn btn-arrow" type="button" onclick={() => onNavigate('router')}>Try the router</button>
        <button class="btn btn-ghost btn-arrow" type="button" onclick={() => onNavigate('paper')}>Read the paper</button>
      </div>
    </div>

    <HeroTokenRace naiveMs={hero.unique_avg} sharedMs={hero.shared_avg} improvement={hero.improvement} />
  </div>
</section>

<section class="kpi-strip" aria-label="Headline measurements">
  <div class="kpi">
    <div class="kpi-value">{pct(hero.improvement)}</div>
    <div class="kpi-label">Avg latency cut (vLLM)</div>
    <div class="kpi-trend">{ms(hero.unique_avg)} -&gt; {ms(hero.shared_avg)}</div>
  </div>
  <div class="kpi">
    <div class="kpi-value">86.38<span class="small">%</span></div>
    <div class="kpi-label">Avg latency cut (SGLang)</div>
    <div class="kpi-trend">same public task family</div>
  </div>
  <div class="kpi">
    <div class="kpi-value">{num(oh.avg_turn_count)}<span class="small">turns</span></div>
    <div class="kpi-label">Public OpenHands trajectory</div>
    <div class="kpi-trend">{num(oh.avg_trajectory_tokens_est)} tokens avg</div>
  </div>
  <div class="kpi">
    <div class="kpi-value">{pct(cls.accuracy, true)}</div>
    <div class="kpi-label">Metadata router accuracy</div>
    <div class="kpi-trend">macro-F1 {num(cls.macro_f1, 3)}</div>
  </div>
</section>

<section class="section">
  <div class="section-inner">
    <div class="two-col">
      <div>
        <p class="eyebrow">Central claim</p>
        <h2>The bottleneck moves before the model does.</h2>
      </div>
      <div class="body">
        <p>Chat serving thinks in <em class="italic">isolated requests</em>. Agent serving accumulates state &mdash; system context, tool schemas, repo facts, diffs, error logs, follow-up edits. The serving layer can act on that shape before changing the model.</p>
        <p>The numbers below are not a model improvement. They are runtime policy improvements <em class="italic">on top of</em> the same Qwen3 weights, on a single rented RTX 3090.</p>
      </div>
    </div>

    <div class="explainer">
      <div class="explainer-cell">
        <span class="step">Step 01 / Observe</span>
        <h4>The trace, not the request.</h4>
        <p>Every agent run is a stream of correlated requests with a long stable preamble. Naive serving prefills the preamble every turn.</p>
      </div>
      <div class="explainer-cell">
        <span class="step">Step 02 / Decide</span>
        <h4>Pick a policy per trace.</h4>
        <p>Cacheable spans, prefix-reuse keys, compaction, max-token prediction, isolation. Six candidate policies are evaluated against each replayed trace.</p>
      </div>
      <div class="explainer-cell">
        <span class="step">Step 03 / Route</span>
        <h4>Tiny model, real decisions.</h4>
        <p>A 5K-parameter metadata MLP achieves 87.5% held-out accuracy without ever touching private content.</p>
      </div>
    </div>
  </div>
</section>

<section class="section">
  <div class="section-inner">
    <div class="section-head row">
      <div>
        <p class="eyebrow">Replay surface</p>
        <h2>Which workloads benefit most?</h2>
      </div>
      <button class="btn btn-arrow" type="button" onclick={() => onNavigate('traces')}>Open the explorer</button>
    </div>

    <div class="workload-grid">
      {#each workloads as row}
        <div class="workload-cell">
          <span class="name">{row.name}</span>
          <span class="gain">{pct(row.avg_gain)}</span>
          <span class="meta">{num(row.count)} traces / {num(row.avg_prompt)} avg tokens / best: {row.top_policy}</span>
          <div class="barlet"><div class="barlet-fill" style="width: {(row.avg_gain / maxGain * 100).toFixed(1)}%"></div></div>
        </div>
      {/each}
    </div>
  </div>
</section>

<section class="section">
  <div class="section-inner">
    <div class="two-col-flip">
      <div>
        <div class="appendix-inventory">
          <div class="appendix-inv-cell">
            <div class="v">{num(inv.synthetic_traces)}</div>
            <div class="l">Generated traces</div>
          </div>
          <div class="appendix-inv-cell">
            <div class="v">{num(inv.policy_rows)}</div>
            <div class="l">Policy SFT rows (public)</div>
          </div>
          <div class="appendix-inv-cell">
            <div class="v">{num(inv.openhands_rows)}</div>
            <div class="l">OpenHands trajectories</div>
          </div>
          <div class="appendix-inv-cell">
            <div class="v">{num(inv.reports)}</div>
            <div class="l">JSON reports</div>
          </div>
        </div>
      </div>
      <div>
        <p class="eyebrow">Data discipline</p>
        <h2>Public + generated only.</h2>
        <div class="body" style="margin-top: 18px;">
          <p>No private command-center content. The synthetic traces are generated app/change examples. SWE-bench and OpenHands trajectories are public benchmark data. The trace proxy is designed to store metadata only - hashes, token counts, timings, routing decisions, and outcomes.</p>
        </div>
      </div>
    </div>
  </div>
</section>
