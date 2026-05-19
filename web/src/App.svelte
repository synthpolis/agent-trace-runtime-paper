<script>
  import Overview from './section/Overview.svelte';
  import Results from './section/Results.svelte';
  import Traces from './section/Traces.svelte';
  import Router from './section/Router.svelte';
  import OpenHands from './section/OpenHands.svelte';
  import Paper from './section/Paper.svelte';
  import DataAppendix from './section/DataAppendix.svelte';

  const NAV = [
    ['overview', 'Overview', Overview],
    ['results', 'Results', Results],
    ['traces', 'Trace Explorer', Traces],
    ['router', 'Router Lab', Router],
    ['openhands', 'Agent Shapes', OpenHands],
    ['paper', 'Paper', Paper],
    ['data', 'Data Appendix', DataAppendix],
  ];

  let active = $state('overview');

  function go(key) {
    active = key;
    requestAnimationFrame(() => {
      window.scrollTo({ top: 0, behavior: 'instant' });
    });
  }

  let Section = $derived(NAV.find(([k]) => k === active)?.[2] ?? Overview);
</script>

<div class="shell">
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="/" aria-label="Agent Trace Runtime" onclick={(e) => { e.preventDefault(); go('overview'); }}>
        <span class="brand-dot" aria-hidden="true"></span>
        <span>ATR</span>
        <strong>Agent Trace Runtime</strong>
      </a>
      <nav class="nav" aria-label="Sections">
        {#each NAV as [key, label], i}
          <button
            class="nav-link {key === active ? 'is-active' : ''}"
            type="button"
            data-section={key}
            data-num={String(i + 1).padStart(2, '0')}
            onclick={() => go(key)}
          >{label}</button>
        {/each}
      </nav>
    </div>
  </header>

  <main id="stage" class="stage" aria-live="polite">
    {#key active}
      <Section onNavigate={go} />
    {/key}
  </main>

  <footer class="footer">
    <div class="footer-inner">
      <span>Agent Trace Runtime / RTX 3090 / Qwen3 AWQ</span>
      <span>Public data only. No private corpus.</span>
      <span>Static site built with Svelte</span>
    </div>
  </footer>
</div>
