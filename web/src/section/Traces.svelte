<script>
  import { filteredTraces, traceDetail, traceFilterOption } from '../lib/data.js';
  import { num, ms, pct } from '../lib/format.js';

  const filters = traceFilterOption();

  let q = $state('');
  let workload = $state('all');
  let traceClass = $state('all');
  let outcome = $state('all');
  let minPromptTokens = $state(0);
  let sort = $state('gain');
  let selectedId = $state(null);

  let result = $derived(filteredTraces({ q, workload, traceClass, outcome, minPromptTokens, sort }));
  let detail = $derived(selectedId ? traceDetail(selectedId) : null);
</script>

<section class="section section-hero">
  <div class="section-inner" style="padding-top: 0;">
    <p class="eyebrow">Section 04 / Trace explorer</p>
    <h1 class="display" style="margin-top: 18px;">720 traces. <em class="italic">Each one replayed six ways.</em></h1>
    <p class="lede" style="margin-top: 28px;">
      Filter by workload, trace class, outcome, or prompt size. Click any row to see the full policy race for that trace. No raw private content is present in this dataset; every row is metadata only.
    </p>
  </div>
</section>

<section class="section">
  <div class="section-inner">
    <div class="explorer-grid">
      <form class="explorer-filters" onsubmit={(e) => e.preventDefault()}>
        <div class="filter-block">
          <label>Search</label>
          <input type="search" placeholder="trace id, app, change..." autocomplete="off" bind:value={q} />
        </div>

        <div class="filter-block">
          <label>Workload</label>
          <select bind:value={workload}>
            <option value="all">all workloads</option>
            {#each filters.workloads as w}
              <option value={w}>{w}</option>
            {/each}
          </select>
        </div>

        <div class="filter-block">
          <label>Trace class</label>
          <select bind:value={traceClass}>
            <option value="all">all classes</option>
            {#each filters.classes as c}
              <option value={c}>{c}</option>
            {/each}
          </select>
        </div>

        <div class="filter-block">
          <label>Outcome</label>
          <div class="chip-group">
            <button class="chip {outcome === 'all' ? 'is-active' : ''}" type="button" onclick={() => outcome = 'all'}>all</button>
            <button class="chip {outcome === 'success' ? 'is-active' : ''}" type="button" onclick={() => outcome = 'success'}>success</button>
            <button class="chip {outcome === 'failure' ? 'is-active' : ''}" type="button" onclick={() => outcome = 'failure'}>failure</button>
          </div>
        </div>

        <div class="filter-block">
          <label>Min prompt tokens</label>
          <input type="number" min="0" step="500" bind:value={minPromptTokens} />
        </div>

        <div class="filter-block">
          <label>Sort by</label>
          <select bind:value={sort}>
            {#each filters.sorts as [key, label]}
              <option value={key}>{label}</option>
            {/each}
          </select>
        </div>
      </form>

      <div class="explorer-results">
        <div class="results-summary">
          <div>
            <div class="v">{num(result.count)}</div>
            <div class="l">matching traces</div>
          </div>
          <div>
            <div class="v phos">{pct(result.avg_gain)}</div>
            <div class="l">avg best-policy gain</div>
          </div>
          <div>
            <div class="v">{num(result.avg_prompt_tokens)}</div>
            <div class="l">avg prompt tokens</div>
          </div>
          <div>
            <div class="v">{num(result.shown)}</div>
            <div class="l">shown below</div>
          </div>
        </div>

        <div class="trace-table">
          <div class="trace-head">
            <span>trace id</span>
            <span class="workload">workload</span>
            <span>requested change</span>
            <span class="tokens">tokens</span>
            <span class="tools">tools</span>
            <span class="gain">gain</span>
          </div>
          {#each result.rows as row}
            <div
              class="trace-row {selectedId === row.trace_id ? 'is-selected' : ''}"
              onclick={() => selectedId = row.trace_id}
              role="button"
              tabindex="0"
              onkeydown={(e) => e.key === 'Enter' && (selectedId = row.trace_id)}
            >
              <span class="id">{row.trace_id}</span>
              <span class="workload">{row.workload}</span>
              <span class="desc">{row.requested_change_short || row.app_description_short}</span>
              <span class="tokens">{num(row.prompt_tokens_est)}</span>
              <span class="tools">{row.tool_call_count}</span>
              <span class="gain">{pct(row.latency_gain_pct)}</span>
            </div>
          {:else}
            <div class="trace-row" style="grid-template-columns: 1fr; text-align: center; color: var(--text-3);">
              <span>No traces match that filter.</span>
            </div>
          {/each}
        </div>

        <div class="trace-detail-host">
          {#if detail}
            <div class="detail-head">
              <div>
                <div class="trace-id">{detail.trace.trace_id} / {detail.trace.workload}</div>
                <h3>{detail.trace.app_name}</h3>
                <div style="color: var(--text-2); font-size: 13px; line-height: 1.5; margin-top: 6px; max-width: 60ch;">
                  {detail.trace.requested_change}
                </div>
                <div class="meta" style="margin-top: 14px;">
                  <span><span style="color: var(--text-3);">class</span> {detail.trace.trace_class}</span>
                  <span><span style="color: var(--text-3);">prompt</span> {num(detail.trace.prompt_tokens_est)} tk</span>
                  <span><span style="color: var(--text-3);">completion</span> {num(detail.trace.completion_tokens)} tk</span>
                  <span><span style="color: var(--text-3);">tools</span> {detail.trace.tool_call_count}</span>
                  <span><span style="color: var(--text-3);">messages</span> {detail.trace.message_count}</span>
                  <span><span style="color: var(--text-3);">success</span> {#if detail.trace.success}<span style="color: var(--phos);">yes</span>{:else}<span style="color: var(--rose);">no</span>{/if}</span>
                </div>
              </div>
            </div>

            {@const maxL = Math.max(1, ...detail.policies.map((p) => p.latency_ms))}
            {@const best = detail.policies[0]?.policy}
            <div class="detail-policies">
              {#each detail.policies as row}
                <div class="policy-row {row.policy === best ? 'is-best' : ''}">
                  <span class="name">{row.policy}</span>
                  <div class="track">
                    <div class="track-fill" style="width: {(row.latency_ms / maxL * 100).toFixed(1)}%"></div>
                  </div>
                  <span class="ms">{num(row.latency_ms)} ms</span>
                  <span class="ttft">ttft {num(row.ttft_ms)}</span>
                </div>
              {/each}
            </div>

            {@const bestRow = detail.policies.find((p) => p.policy === best)}
            <div class="callout" style="margin-top: 18px;">
              <strong style="color: var(--phos);">{best}</strong> wins this trace. {bestRow?.notes ?? ''}.
            </div>
          {:else}
            <div class="empty">Select a trace to see its policy replay.</div>
          {/if}
        </div>
      </div>
    </div>
  </div>
</section>
