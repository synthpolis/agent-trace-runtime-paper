// Pulls the JSON reports and NDJSON datasets from the repo root and writes a
// single bundle of generated JSON modules for Vite to import.
//
// Run via: npm run prepare-data

import { readFileSync, writeFileSync, readdirSync, mkdirSync, existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(__dirname, '..', '..'); // /artifact/agent-trace-runtime
const REPORTS_DIR = join(ROOT, 'reports');
const DATA_DIR = join(ROOT, 'data');
const OUT_DIR = join(__dirname, '..', 'src', 'data', 'generated');

if (!existsSync(OUT_DIR)) mkdirSync(OUT_DIR, { recursive: true });

function readJson(path) {
  return JSON.parse(readFileSync(path, 'utf-8'));
}

function readNdjson(path) {
  return readFileSync(path, 'utf-8')
    .split('\n')
    .filter((line) => line.trim().length > 0)
    .map((line) => JSON.parse(line));
}

const reports = {};
for (const name of readdirSync(REPORTS_DIR)) {
  if (!name.endsWith('.json')) continue;
  const key = name.replace(/\.json$/, '');
  reports[key] = readJson(join(REPORTS_DIR, name));
}

const datasets = {
  synthetic_traces: readNdjson(join(DATA_DIR, 'synthetic_traces.ndjson')),
  swe_bench_verified_tasks: readNdjson(join(DATA_DIR, 'swe_bench_verified_tasks.ndjson')),
  policy_sft_public: readNdjson(join(DATA_DIR, 'policy_sft_public.jsonl')),
};

const reportSizes = Object.fromEntries(
  Object.entries(reports).map(([k, v]) => [k, JSON.stringify(v).length])
);
const datasetSizes = Object.fromEntries(
  Object.entries(datasets).map(([k, v]) => [k, v.length])
);

writeFileSync(join(OUT_DIR, 'reports.json'), JSON.stringify(reports));
writeFileSync(join(OUT_DIR, 'dataset.json'), JSON.stringify(datasets));

console.log('[prepare-data] wrote', Object.keys(reports).length, 'reports and', Object.keys(datasets).length, 'datasets');
console.log('[prepare-data] report bytes:', reportSizes);
console.log('[prepare-data] dataset rows:', datasetSizes);
