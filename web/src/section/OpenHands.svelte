<script>
  import { openhandsView } from '../lib/data.js';
  import { num } from '../lib/format.js';
  import Histogram from '../viz/Histogram.svelte';

  let repo = $state('all');
  let sort = $state('tokens');
  let view = $derived(openhandsView({ repo, sort }));
</script>

<section class="section section-hero">
  <div class="section-inner" style="padding-top: 0;">
    <p class="eyebrow">Section 05 / Agent shapes</p>
    <h1 class="display" style="margin-top: 18px;">Public agent trajectories are <em class="italic">long</em>.</h1>
    <p class="lede" style="margin-top: 28px;">
      The OpenHands / SWE-Hero sample is the sanity check that the central claim holds outside this artifact. Real coding-agent runs accumulate a lot of state across a lot of turns. Sort and filter to inspect them.
    </p>
  </div>
</section>

<section class="section">
  <div class="section-inner">
    <form class="explorer-filters" style="position: static; display: grid; grid-template-columns: repeat(2, minmax(220px, 1fr)); gap: 22px; margin-bottom: 28px;" onsubmit={(e) => e.preventDefault()}>
      <div class="filter-block" style="margin-bottom: 0;">
        <label>Repository</label>
        <select bind:value={repo}>
          {#each view.repos as r}
            <option value={r}>{r}</option>
          {/each}
        </select>
      </div>
      <div class="filter-block" style="margin-bottom: 0;">
        <label>Sort by</label>
        <select bind:value={sort}>
          <option value="tokens">estimated tokens</option>
          <option value="turns">turn count</option>
          <option value="prefill">prefill-heavy score</option>
          <option value="patch">patch tokens</option>
        </select>
      </div>
    </form>

    <div class="results-summary" style="margin-bottom: 28px;">
      <div>
        <div class="v">{num(view.summary.count)}</div>
        <div class="l">trajectories</div>
      </div>
      <div>
        <div class="v">{num(view.summary.avg_turns, 1)}</div>
        <div class="l">avg turns / trajectory</div>
      </div>
      <div>
        <div class="v">{num(view.summary.avg_tokens)}</div>
        <div class="l">avg tokens / trajectory</div>
      </div>
      <div>
        <div class="v phos">{num(view.summary.avg_prefill, 2)}</div>
        <div class="l">avg prefill-heavy score</div>
      </div>
    </div>

    <Histogram rows={view.rows} />

    <table class="oh-table" style="margin-top: 28px;">
      <thead>
        <tr>
          <th>Repo</th>
          <th>Instance</th>
          <th class="num">Turns</th>
          <th class="num">Est. tokens</th>
          <th class="num">Max turn</th>
          <th class="num">Patch</th>
          <th class="num">Prefill score</th>
        </tr>
      </thead>
      <tbody>
        {#each view.rows as row}
          <tr>
            <td>{row.repo}</td>
            <td style="color: var(--text-3); font-size: 11px;">{row.instance_id.slice(0, 32)}...</td>
            <td class="num">{num(row.turn_count)}</td>
            <td class="num">{num(row.estimated_trajectory_tokens)}</td>
            <td class="num">{num(row.max_turn_tokens)}</td>
            <td class="num">{num(row.patch_tokens)}</td>
            <td class="num" style="color: var(--phos);">{num(row.prefill_heavy_score, 2)}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
</section>
