<script>
  import { PAPER_SECTIONS } from '../lib/data.js';

  let activeKey = $state(PAPER_SECTIONS[0][0]);
  let active = $derived(PAPER_SECTIONS.find(([k]) => k === activeKey)?.[1] ?? PAPER_SECTIONS[0][1]);
</script>

<section class="section section-hero">
  <div class="section-inner" style="padding-top: 0;">
    <p class="eyebrow">Section 06 / Paper</p>
    <h1 class="display" style="margin-top: 18px;">The argument, <em class="italic">separated from the dashboard</em>.</h1>
    <p class="lede" style="margin-top: 28px;">
      For people who want the thesis, method, results, limitations, and privacy stance without clicking through every chart.
    </p>
  </div>
</section>

<section class="section">
  <div class="section-inner">
    <nav class="paper-tabs" aria-label="Paper sections">
      {#each PAPER_SECTIONS as [key, section], i}
        <button
          class="paper-tab {key === activeKey ? 'is-active' : ''}"
          type="button"
          onclick={() => activeKey = key}
        ><span class="paper-tab-num">{String(i + 1).padStart(2, '0')}</span>{section.title}</button>
      {/each}
    </nav>

    <div class="paper-body">
      <div>
        <h2>{active.title}</h2>
      </div>
      <div>
        <p class="lede" style="margin-bottom: 32px;">{active.lede}</p>
        <ol class="paper-points">
          {#each active.bullets as bullet}
            <li>{bullet}</li>
          {/each}
        </ol>
      </div>
    </div>
  </div>
</section>
