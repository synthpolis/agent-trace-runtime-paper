// Number formatters mirroring the Python jinja filters.

export function num(value, digits = 0) {
  const n = Number(value);
  if (!Number.isFinite(n)) return '0';
  const isInt = Math.abs(n - Math.round(n)) < 1e-6;
  if (isInt || digits === 0) return n.toLocaleString('en-US', { maximumFractionDigits: 0 });
  return n.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

export function ms(value) {
  const n = Number(value) || 0;
  return n.toLocaleString('en-US', { maximumFractionDigits: 0 }) + ' ms';
}

export function pct(value, scale = false) {
  let n = Number(value) || 0;
  if (scale) n *= 100;
  const decimals = Math.abs(n) >= 10 ? 1 : 2;
  return n.toLocaleString('en-US', { minimumFractionDigits: decimals, maximumFractionDigits: decimals }) + '%';
}

export function comma(value) {
  return Number(value).toLocaleString('en-US');
}
