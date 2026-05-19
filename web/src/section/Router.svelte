<script>
  import { routerScenario } from '../lib/data.js';
  import { num, ms, pct, comma } from '../lib/format.js';

  let promptTokens = $state(6400);
  let completionTokens = $state(384);
  let toolCalls = $state(5);
  let messageCount = $state(10);
  let cacheState = $state('warm');

  let scenario = $derived(routerScenario({
    promptTokens,
    completionTokens,
    toolCalls,
    messageCount,
    cacheState,
  }));
</script>

<section class="section section-hero">
  <div class="section-inner" style="padding-top: 0;">
    <p class="eyebrow">Section 03 / Router lab</p>
    <h1 class="display" style="margin-top: 18px;">Change the trace shape. <em class="italic">Watch the policy move.</em></h1>
    <p class="lede" style="margin-top: 28px;">
      Deterministic replay. Drag the sliders and the runtime evaluates all six candidate policies against the resulting trace shape. The winner is the lowest predicted latency under the same Qwen3-4B-AWQ baseline as the live runs.
    </p>
  </div>
</section>

<section class="section">
  <div class="section-inner">
    <div class="router-grid">
      <div class="router-controls">
        <h3>Trace shape</h3>

        <div class="control">
          <div class="control-head">
            <label for="rt-prompt">Prompt tokens</label>
            <span class="value">{comma(promptTokens)}<span class="unit">tk</span></span>
          </div>
          <input id="rt-prompt" type="range" min="128" max="32000" step="128" bind:value={promptTokens} />
        </div>

        <div class="control">
          <div class="control-head">
            <label for="rt-completion">Completion tokens</label>
            <span class="value">{comma(completionTokens)}<span class="unit">tk</span></span>
          </div>
          <input id="rt-completion" type="range" min="16" max="4096" step="16" bind:value={completionTokens} />
        </div>

        <div class="control">
          <div class="control-head">
            <label for="rt-tools">Tool calls in turn</label>
            <span class="value">{toolCalls}</span>
          </div>
          <input id="rt-tools" type="range" min="0" max="32" step="1" bind:value={toolCalls} />
        </div>

        <div class="control">
          <div class="control-head">
            <label for="rt-messages">Message count</label>
            <span class="value">{messageCount}</span>
          </div>
          <input id="rt-messages" type="range" min="1" max="80" step="1" bind:value={messageCount} />
        </div>

        <div class="control">
          <div class="control-head">
            <label>Cache state</label>
            <span class="value">{cacheState}</span>
          </div>
          <div class="toggle-group" role="radiogroup">
            <button class="toggle {cacheState === 'warm' ? 'is-active' : ''}" type="button" onclick={() => cacheState = 'warm'}>warm</button>
            <button class="toggle {cacheState === 'cold' ? 'is-active' : ''}" type="button" onclick={() => cacheState = 'cold'}>cold</button>
            <button class="toggle {cacheState === 'none' ? 'is-active' : ''}" type="button" onclick={() => cacheState = 'none'}>none</button>
          </div>
        </div>
      </div>

      <div class="router-output">
        <div class="router-verdict">
          <div>
            <div class="verdict-label">Best policy / verdict</div>
            <div class="verdict-policy">{scenario.best.policy}</div>
            <div class="verdict-class">trace class <strong>{scenario.trace_class}</strong> &middot; baseline {ms(scenario.baseline.latency_ms)} &middot; selected {ms(scenario.best.latency_ms)}</div>
          </div>
          <div class="verdict-gain">
            <div class="v">{pct(scenario.gain)}</div>
            <div class="l">latency cut vs naive</div>
          </div>
        </div>

        <div class="detail-policies">
          {#each scenario.results as row}
            <div class="policy-row {row.policy === scenario.best.policy ? 'is-best' : ''}">
              <span class="name">{row.policy}</span>
              <div class="track">
                <div class="track-fill" style="width: {(row.latency_ms / scenario.max_latency * 100).toFixed(1)}%"></div>
              </div>
              <span class="ms">{num(row.latency_ms)} ms</span>
              <span class="ttft">ttft {num(row.ttft_ms)}</span>
            </div>
          {/each}
        </div>

        <div class="callout {scenario.gain < 5 ? 'callout-amber' : ''}">
          <strong>Why this policy?</strong> {scenario.best.notes}.
        </div>
      </div>
    </div>
  </div>
</section>

<section class="section">
  <div class="section-inner">
    <div class="two-col">
      <div>
        <p class="eyebrow">How to read this</p>
        <h2>The router is shape-aware, not content-aware.</h2>
      </div>
      <div class="body">
        <p>The router sees only metadata: prompt size, decode size, tool count, prefix hash, message history. No content, no embeddings, no private corpus. That is the whole point: <span class="italic">runtime policy is a serving decision, not a content decision.</span></p>
        <p>Crank the prompt to 16K with a warm prefix - <strong style="color: var(--phos);">prefix-aware-routing</strong> or <strong style="color: var(--phos);">policy-model</strong> dominates. Drop the prompt and turn the cache off - <strong style="color: var(--amber);">max-token-prediction</strong> or <strong style="color: var(--amber);">naive</strong> take over. The decision is mechanical.</p>
      </div>
    </div>
  </div>
</section>
