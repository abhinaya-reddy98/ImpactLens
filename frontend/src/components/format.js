const nf = (digits) => new Intl.NumberFormat('en-US', { maximumFractionDigits: digits, minimumFractionDigits: digits });
const missing = (v) => v === null || v === undefined || Number.isNaN(v);

export const num = (v, digits = 0) => (missing(v) ? '—' : nf(digits).format(v));
export const pct = (v, digits = 1) => (missing(v) ? '—' : `${nf(digits).format(v)}%`);
export const kwh = (v, digits = 1) => (missing(v) ? '—' : `${nf(digits).format(v)} kWh`);
export const pValue = (p) => (missing(p) ? '—' : p < 0.001 ? '<0.001' : p.toFixed(3));
export const compact = (v) =>
  missing(v) ? '—' : new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 }).format(v);
export const monthLabel = (ym) =>
  new Date(`${ym}-01T00:00:00`).toLocaleString('en-US', { month: 'short', year: '2-digit' });
export const shortName = (name) => name.replace(/ (Program|Adoption|Challenge|Replacement)$/, '');
