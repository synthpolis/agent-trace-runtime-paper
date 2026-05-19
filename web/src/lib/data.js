// All client-side aggregations over the bundled JSON.
// Ported from src/agent_trace_runtime/web_data.py.

import reports from '../data/generated/reports.json';
import datasets from '../data/generated/dataset.json';
import { classifyTrace, POLICIES, replayPolicy } from './policy.js';

const BENCHMARK_FILES = [
  ['vllm-swe', 'vLLM / SWE-bench Verified', 'live_swe_verified_prefill_benchmark', 'Public SWE issue prompts with repeated agent preamble.'],
  ['sglang-swe', 'SGLang / SWE-bench Verified', 'sglang_swe_verified_prefill_benchmark', 'Second backend check on the same public task shape.'],
  ['sglang-success', 'SGLang / Success Controlled', 'sglang_swe_verified_success_benchmark', 'Same task success requirement, CUDA graph disabled.'],
  ['sglang-8b', 'SGLang / Qwen3-8B-AWQ Smoke', 'sglang_qwen3_8b_swe_smoke_benchmark', '8B fit and prefix behavior on one 24 GB RTX 3090.'],
  ['vllm-generated', 'vLLM / Generated Public Apps', 'live_vllm_prefill_benchmark', 'Synthetic app/change tasks designed for public sharing.'],
  ['vllm-freeform', 'vLLM / Freeform Completion', 'live_vllm_benchmark', 'Counterexample: shared prefix is not automatically enough.'],
];

export const PAPER_SECTIONS = [
  ['abstract', {
    title: 'Abstract',
    lede: 'Agent inference is not chat inference with a longer prompt. Agents repeatedly resend stable state, tool contracts, repo facts, failures, diffs, and plans. That changes the serving problem from single-turn generation to runtime policy control.',
    bullets: [
      'One rented RTX 3090 was enough to surface a large prefill-side effect.',
      'Public SWE-bench prompts improved 69.33% on vLLM and 86.38% on SGLang when stable prefixes were shared.',
      'A metadata router reached 87.5% held-out accuracy without training on private user data.',
    ],
  }],
  ['claim', {
    title: 'Central Claim',
    lede: 'The unit of optimization should be the agent trace, not the chat request. Once context repeats across turns and tasks, runtime decisions can improve latency and cost without touching model weights.',
    bullets: [
      'Prefix reuse matters most when the stable context is large and repeated.',
      'Prompt compaction matters when long traces contain stale prose but important IDs, errors, and diffs.',
      'Max-token prediction matters when decode budgets are padded for safety.',
      'Isolation matters when prefill-heavy jobs block short edit jobs.',
    ],
  }],
  ['method', {
    title: 'Method',
    lede: 'The artifact combines a privacy-preserving trace schema, deterministic replay, live vLLM/SGLang measurements, public agent trajectory shape analysis, and a tiny router trained on metadata labels.',
    bullets: [
      'Trace fields store hashes, token counts, timings, cache keys, workload labels, and outcomes.',
      'Replay compares naive serving against exact cache, prefix routing, compaction, decode budgeting, and a learned policy.',
      'Live GPU runs use Qwen3 AWQ models on the RTX 3090 through OpenAI-compatible serving stacks.',
    ],
  }],
  ['results', {
    title: 'Results',
    lede: 'The strongest result is not a single number. It is consistency across independent views: live public prompts, generated public prompts, replay, and OpenHands trajectory shapes.',
    bullets: [
      'vLLM Qwen3-4B-AWQ: 69.33% avg latency reduction on public SWE-bench Verified prompts.',
      'SGLang Qwen3-4B-AWQ: 86.38% avg latency reduction on the same task family.',
      'Success-controlled SGLang: 47.56% avg latency reduction with 100% success in both modes.',
      'OpenHands public trajectories average 122.5 turns and 37.7k estimated tokens.',
    ],
  }],
  ['limitations', {
    title: 'Limitations',
    lede: 'This is a first research artifact, not a final benchmark suite. The important move is making the runtime control surface visible and measurable.',
    bullets: [
      'The success-controlled benchmark is a runtime classification task, not a full SWE-bench solve.',
      'SGLang and vLLM were installed into the same remote environment during exploration; future runs should split venvs.',
      'The Qwen LoRA router experiments are documented negative and smoke results; the metadata classifier is the practical router.',
    ],
  }],
  ['privacy', {
    title: 'Privacy',
    lede: 'The public artifact is intentionally built from public datasets and generated traces. Private command-center content is not a training corpus.',
    bullets: [
      'Synthetic traces are generated app/change examples.',
      'SWE-bench and OpenHands/SWE-Hero rows are public benchmark data.',
      'The trace proxy is designed to store metadata only: hashes, counts, timings, routing decisions, and outcomes.',
    ],
  }],
];

const toNum = (v, fallback = 0) => {
  const n = Number(v);
  return Number.isFinite(n) ? n : fallback;
};
const toInt = (v, fallback = 0) => {
  const n = parseInt(v, 10);
  return Number.isFinite(n) ? n : fallback;
};
const round = (v, digits = 2) => {
  const f = Math.pow(10, digits);
  return Math.round(v * f) / f;
};

export function pctChange(before, after) {
  if (!before) return 0;
  return round((before - after) / before * 100, 2);
}

export function shortText(value, limit = 150) {
  const text = String(value ?? '').split(/\s+/).filter(Boolean).join(' ');
  if (text.length <= limit) return text;
  return text.slice(0, limit - 1).replace(/\s+$/, '') + '...';
}

export const synthetic = datasets.synthetic_traces;
export const sweTasks = datasets.swe_bench_verified_tasks;
export const policySft = datasets.policy_sft_public;
export const openhands = reports.openhands_trace_shapes;
export const demoReport = reports.demo_report;
export const sweep = reports.swe_prefix_length_sweep?.results ?? [];
export const classifier = reports.metadata_policy_classifier_report;

export const benchmarkCards = BENCHMARK_FILES.map(([key, title, file, note]) => {
  const payload = reports[file] ?? {};
  const summary = payload.summary ?? {};
  const unique = summary['unique-prefix'] ?? {};
  const shared = summary['shared-prefix'] ?? {};
  const uniqueAvg = toNum(unique.avg_latency_ms);
  const sharedAvg = toNum(shared.avg_latency_ms);
  return {
    key,
    title,
    note,
    model: payload.model ?? 'Qwen/Qwen3-4B-AWQ',
    count: toInt(unique.count ?? shared.count),
    unique_avg: round(uniqueAvg, 2),
    shared_avg: round(sharedAvg, 2),
    unique_p95: round(toNum(unique.p95_latency_ms), 2),
    shared_p95: round(toNum(shared.p95_latency_ms), 2),
    improvement: round(toNum(summary.shared_prefix_improvement_pct), 2),
    unique_tps: round(toNum(unique.avg_tokens_per_s), 2),
    shared_tps: round(toNum(shared.avg_tokens_per_s), 2),
    unique_success: unique.success_rate ?? null,
    shared_success: shared.success_rate ?? null,
    raw_personal_data_used: Boolean(payload.raw_personal_data_used),
  };
});

const replayByTrace = (() => {
  const grouped = {};
  for (const row of (demoReport?.results ?? [])) {
    const id = String(row.trace_id ?? '');
    (grouped[id] ??= []).push(row);
  }
  return grouped;
})();

export const traceRows = synthetic.map((record) => {
  const id = String(record.trace_id);
  const results = replayByTrace[id] ?? [];
  const naive = results.find((r) => r.policy === 'naive');
  const policyModel = results.find((r) => r.policy === 'policy-model');
  const best = results.length ? results.reduce((b, r) => (toNum(r.latency_ms) < toNum(b.latency_ms) ? r : b)) : null;
  const naiveLatency = toNum((naive ?? record).latency_ms);
  const bestLatency = toNum((best ?? policyModel ?? naive ?? record).latency_ms);
  return {
    ...record,
    trace_class: classifyTrace(record),
    naive_latency_ms: round(naiveLatency, 2),
    policy_latency_ms: round(toNum(policyModel?.latency_ms), 2),
    best_policy: best?.policy ?? 'naive',
    best_latency_ms: round(bestLatency, 2),
    latency_gain_pct: pctChange(naiveLatency, bestLatency),
    prompt_tokens_est: toInt(record.prompt_tokens_est),
    completion_tokens: toInt(record.completion_tokens),
    tool_call_count: toInt(record.tool_call_count),
    message_count: toInt(record.message_count),
    app_description_short: shortText(record.app_description, 96),
    requested_change_short: shortText(record.requested_change, 116),
  };
});

export function filteredTraces({ q = '', workload = 'all', traceClass = 'all', outcome = 'all', minPromptTokens = 0, sort = 'gain', limit = 40 } = {}) {
  const query = q.trim().toLowerCase();
  let rows = traceRows;
  if (query) {
    rows = rows.filter((row) =>
      String(row.trace_id ?? '').toLowerCase().includes(query)
      || String(row.app_name ?? '').toLowerCase().includes(query)
      || String(row.requested_change ?? '').toLowerCase().includes(query)
      || String(row.workload ?? '').toLowerCase().includes(query)
    );
  }
  if (workload !== 'all') rows = rows.filter((r) => r.workload === workload);
  if (traceClass !== 'all') rows = rows.filter((r) => r.trace_class === traceClass);
  if (outcome !== 'all') {
    const expected = outcome === 'success';
    rows = rows.filter((r) => Boolean(r.success) === expected);
  }
  if (minPromptTokens) rows = rows.filter((r) => toInt(r.prompt_tokens_est) >= minPromptTokens);

  const sorters = {
    gain: (r) => toNum(r.latency_gain_pct),
    latency: (r) => toNum(r.naive_latency_ms),
    tokens: (r) => toNum(r.prompt_tokens_est),
    tools: (r) => toNum(r.tool_call_count),
  };
  const sorter = sorters[sort] ?? sorters.gain;
  rows = rows.slice().sort((a, b) => sorter(b) - sorter(a));
  const selected = rows.slice(0, limit);
  return {
    rows: selected,
    count: rows.length,
    shown: selected.length,
    avg_gain: rows.length ? round(rows.reduce((s, r) => s + toNum(r.latency_gain_pct), 0) / rows.length, 2) : 0,
    avg_prompt_tokens: rows.length ? round(rows.reduce((s, r) => s + toInt(r.prompt_tokens_est), 0) / rows.length, 1) : 0,
  };
}

export function traceDetail(traceId) {
  const row = traceRows.find((r) => r.trace_id === traceId);
  if (!row) return null;
  const policies = (replayByTrace[traceId] ?? []).slice().sort((a, b) => toNum(a.latency_ms) - toNum(b.latency_ms));
  const maxLatency = Math.max(1, ...policies.map((p) => toNum(p.latency_ms)));
  return {
    trace: row,
    policies: policies.map((p) => ({ ...p, bar: Math.max(4, (toNum(p.latency_ms) / maxLatency) * 100) })),
  };
}

export function traceFilterOption() {
  const workloads = new Set();
  const classes = new Set();
  for (const row of traceRows) {
    workloads.add(String(row.workload));
    classes.add(String(row.trace_class));
  }
  return {
    workloads: Array.from(workloads).sort(),
    classes: Array.from(classes).sort(),
    sorts: [
      ['gain', 'largest policy gain'],
      ['latency', 'slowest naive run'],
      ['tokens', 'largest prompt'],
      ['tools', 'most tools'],
    ],
  };
}

export function workloadStat() {
  const grouped = {};
  for (const row of traceRows) {
    (grouped[String(row.workload)] ??= []).push(row);
  }
  return Object.entries(grouped)
    .map(([name, rows]) => {
      const policyCounts = {};
      for (const r of rows) {
        const p = String(r.best_policy);
        policyCounts[p] = (policyCounts[p] ?? 0) + 1;
      }
      const topPolicy = Object.entries(policyCounts).sort((a, b) => b[1] - a[1])[0]?.[0] ?? 'naive';
      return {
        name,
        count: rows.length,
        avg_gain: round(rows.reduce((s, r) => s + toNum(r.latency_gain_pct), 0) / rows.length, 2),
        avg_prompt: Math.round(rows.reduce((s, r) => s + toInt(r.prompt_tokens_est), 0) / rows.length),
        avg_latency: Math.round(rows.reduce((s, r) => s + toNum(r.naive_latency_ms), 0) / rows.length),
        top_policy: topPolicy,
      };
    })
    .sort((a, b) => b.avg_gain - a.avg_gain);
}

export function openhandsView({ repo = 'all', sort = 'tokens', limit = 30 } = {}) {
  const all = openhands?.rows ?? [];
  let rows = all;
  if (repo !== 'all') rows = rows.filter((r) => r.repo === repo);
  const sorters = {
    tokens: (r) => toNum(r.estimated_trajectory_tokens),
    turns: (r) => toNum(r.turn_count),
    prefill: (r) => toNum(r.prefill_heavy_score),
    patch: (r) => toNum(r.patch_tokens),
  };
  rows = rows.slice().sort((a, b) => (sorters[sort] ?? sorters.tokens)(b) - (sorters[sort] ?? sorters.tokens)(a));
  const count = rows.length;
  const summary = {
    count,
    avg_turns: count ? round(rows.reduce((s, r) => s + toInt(r.turn_count), 0) / count, 1) : 0,
    avg_tokens: count ? round(rows.reduce((s, r) => s + toInt(r.estimated_trajectory_tokens), 0) / count, 1) : 0,
    avg_prefill: count ? round(rows.reduce((s, r) => s + toNum(r.prefill_heavy_score), 0) / count, 2) : 0,
  };
  const repos = ['all', ...Array.from(new Set(all.map((r) => String(r.repo)))).sort()];
  return { rows: rows.slice(0, limit), summary, repos, sort, repo };
}

export function routerScenario({ promptTokens = 6400, completionTokens = 384, toolCalls = 5, messageCount = 10, cacheState = 'warm' } = {}) {
  const prefixHash = cacheState !== 'none' ? 'scenario-prefix' : 'no-prefix';
  const record = {
    trace_id: 'scenario',
    prompt_tokens_est: promptTokens,
    completion_tokens: completionTokens,
    tool_call_count: toolCalls,
    tool_definition_count: Math.max(toolCalls, 1),
    message_count: messageCount,
    prefix_hash: prefixHash,
    latency_ms: 0,
    success: true,
  };
  const warmPrefixes = (cacheState === 'warm' && prefixHash !== 'no-prefix') ? new Set([prefixHash]) : new Set();
  const results = POLICIES.map((p) => replayPolicy(record, p, new Set(warmPrefixes)));
  const sorted = results.slice().sort((a, b) => a.latency_ms - b.latency_ms);
  const best = sorted[0];
  const baseline = results.find((r) => r.policy === 'naive');
  return {
    trace_class: classifyTrace(record),
    results: sorted,
    best,
    baseline,
    gain: pctChange(baseline.latency_ms, best.latency_ms),
    max_latency: Math.max(1, ...results.map((r) => r.latency_ms)),
  };
}

export function modelCards() {
  const cls = reports.metadata_policy_classifier_report ?? {};
  const v1 = reports.policy_lora_train_report ?? {};
  const v2 = reports.policy_lora_v2_train_report ?? {};
  const lora4b = reports.policy_lora_qwen3_4b_smoke_report ?? {};
  return [
    {
      name: 'Metadata MLP router',
      status: 'practical router',
      before: null,
      after: cls.accuracy,
      macro_f1: cls.macro_f1,
      rows: `${cls.train_rows} train / ${cls.eval_rows} eval`,
      note: 'Metadata-only policy classifier. This is the route worth using.',
    },
    {
      name: 'Qwen3-0.6B LoRA v1',
      status: 'positive but biased',
      before: v1.before?.accuracy,
      after: v1.after?.accuracy,
      macro_f1: v1.after?.macro_f1,
      rows: `${v1.train_rows} train / ${v1.eval_rows} eval`,
      note: 'Learned the shape but over-preferred prefix-aware-routing.',
    },
    {
      name: 'Qwen3-0.6B LoRA v2',
      status: 'negative result',
      before: v2.before?.accuracy,
      after: v2.after?.accuracy,
      macro_f1: v2.after?.macro_f1,
      rows: `${v2.train_rows} train / ${v2.eval_rows} eval`,
      note: 'Free-form SFT collapsed toward max-token-prediction.',
    },
    {
      name: 'Qwen3-4B LoRA smoke',
      status: 'fits on 3090',
      before: lora4b.before?.accuracy,
      after: lora4b.after?.accuracy,
      macro_f1: lora4b.after?.macro_f1,
      rows: `${lora4b.train_rows} train / ${lora4b.eval_rows} eval`,
      note: '20-step smoke test only, useful as feasibility evidence.',
    },
  ];
}

export function reportManifest() {
  return Object.entries(reports)
    .map(([name, payload]) => ({
      name: `${name}.json`,
      rows: Array.isArray(payload?.rows) ? payload.rows.length : (Array.isArray(payload?.results) ? payload.results.length : 0),
      summary: payload?.summary ? 'yes' : 'no',
      private: payload?.raw_personal_data_used ? 'yes' : 'no',
    }))
    .sort((a, b) => a.name.localeCompare(b.name));
}

export const inventory = {
  synthetic_traces: synthetic.length,
  swe_tasks: sweTasks.length,
  policy_rows: policySft.length,
  openhands_rows: (openhands?.rows ?? []).length,
  reports: Object.keys(reports).length,
};

export const publicReport = {
  title: 'Agent Traces Are Not Chat',
  subtitle: 'An interactive paper for runtime policy optimization.',
  hero: benchmarkCards[0],
  benchmarks: benchmarkCards,
  openhands_summary: openhands?.summary ?? {},
  policy_summary: demoReport?.summary ?? {},
  classifier,
  sweep,
  privacy: demoReport?.privacy ?? {},
  inventory,
};
