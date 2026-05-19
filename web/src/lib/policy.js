// Replay policies for agent serving traces.
// Ported from src/agent_trace_runtime/policies.py — keep behavior in sync.

const VAST_3090_USD_PER_HOUR = 0.133;

export const POLICIES = [
  'naive',
  'exact-prefix-cache',
  'prefix-aware-routing',
  'prompt-compaction',
  'max-token-prediction',
  'policy-model',
];

export function classifyTrace(record) {
  const promptTokens = Number(record.prompt_tokens_est ?? record.prompt_tokens ?? 0);
  const completionTokens = Number(record.completion_tokens ?? 0);
  const toolCount = Number(record.tool_call_count ?? record.tool_definition_count ?? 0);
  if (promptTokens > 12000) return 'long-context';
  if (toolCount >= 3) return 'tool-loop';
  if (promptTokens > completionTokens * 8) return 'prefill-heavy';
  if (completionTokens > promptTokens) return 'decode-heavy';
  return 'balanced';
}

function estimateBaseline(record) {
  const latency = Number(record.latency_ms ?? 0);
  const ttft = Number(record.ttft_ms ?? 0);
  if (latency > 0) {
    return [latency, ttft || latency * 0.35];
  }
  const promptTokens = Number(record.prompt_tokens_est ?? 0);
  const completionTokens = Number(record.completion_tokens ?? 256);
  const toolCount = Number(record.tool_call_count ?? record.tool_definition_count ?? 0);
  const ttftEst = 90 + promptTokens * 0.17 + toolCount * 60;
  const decode = completionTokens * 19;
  const latencyEst = ttftEst + decode + toolCount * 220;
  return [latencyEst, ttftEst];
}

export function replayPolicy(record, policy, seenPrefixes) {
  let [latency, ttft] = estimateBaseline(record);
  const prefixHash = String(record.prefix_hash ?? 'no-prefix');
  const traceClass = classifyTrace(record);
  let cacheHit = prefixHash !== 'no-prefix' && seenPrefixes.has(prefixHash);
  const success = Boolean(record.success ?? true);
  let notes = traceClass;

  switch (policy) {
    case 'naive':
      cacheHit = false;
      break;
    case 'exact-prefix-cache':
      if (cacheHit) {
        ttft *= 0.55;
        latency *= 0.82;
        notes += ' / reused exact prefix';
      }
      break;
    case 'prefix-aware-routing':
      if (cacheHit) {
        ttft *= 0.42;
        latency *= 0.74;
        notes += ' / routed to warm prefix';
      } else if (traceClass === 'prefill-heavy' || traceClass === 'long-context') {
        latency *= 0.91;
        ttft *= 0.88;
        notes += ' / isolated prefill';
      }
      break;
    case 'prompt-compaction':
      if (traceClass === 'long-context' || traceClass === 'prefill-heavy') {
        latency *= 0.78;
        ttft *= 0.70;
        notes += ' / compacted stable context';
      } else if (traceClass === 'tool-loop') {
        latency *= 0.92;
      }
      break;
    case 'max-token-prediction':
      if (traceClass === 'decode-heavy' || traceClass === 'balanced' || traceClass === 'tool-loop') {
        latency *= 0.86;
        notes += ' / reduced decode slack';
      }
      break;
    case 'policy-model':
      if (cacheHit) {
        ttft *= 0.40;
        latency *= 0.70;
        notes += ' / warm-prefix route';
      } else if (traceClass === 'long-context' || traceClass === 'prefill-heavy') {
        ttft *= 0.68;
        latency *= 0.76;
        notes += ' / compact + isolate prefill';
      } else if (traceClass === 'tool-loop') {
        latency *= 0.80;
        notes += ' / predicted short decode after tool burst';
      } else if (traceClass === 'decode-heavy') {
        latency *= 0.84;
        notes += ' / tightened max tokens';
      } else {
        latency *= 0.90;
      }
      break;
    default:
      throw new Error(`unknown policy: ${policy}`);
  }

  if (prefixHash !== 'no-prefix') seenPrefixes.add(prefixHash);

  const cost = (latency / 1000 / 3600) * VAST_3090_USD_PER_HOUR;
  return {
    policy,
    latency_ms: round(latency, 2),
    ttft_ms: round(ttft, 2),
    cache_hit: cacheHit,
    success,
    cost_usd: round(cost, 8),
    notes,
  };
}

function round(value, digits = 2) {
  const factor = Math.pow(10, digits);
  return Math.round(value * factor) / factor;
}
