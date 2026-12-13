import { useApi } from '../hooks/useApi.js';
import { useFilters } from '../hooks/useFilters.js';

export default function FilterBar() {
  const { data, error } = useApi('/api/filters');
  const { filters, setFilter, reset } = useFilters();
  const select = (name, label, options) => (
    <label>
      {label}
      <select value={filters[name]} onChange={(e) => setFilter(name, e.target.value)} disabled={!data}>
        <option value="">All</option>
        {options.map(([value, text]) => <option key={value} value={value}>{text}</option>)}
      </select>
    </label>
  );
  return (
    <div className="filters">
      {select('campaign_id', 'Campaign', (data?.campaigns || []).map((c) => [c.campaign_id, c.campaign_name]))}
      {select('region', 'Region', (data?.regions || []).map((r) => [r, r]))}
      {select('customer_segment', 'Customer segment', (data?.customer_segments || []).map((s) => [s, s]))}
      <button type="button" onClick={reset} disabled={!Object.values(filters).some(Boolean)}>Clear filters</button>
      {error && <span className="filter-error" role="alert">Filters unavailable: {error}</span>}
    </div>
  );
}
