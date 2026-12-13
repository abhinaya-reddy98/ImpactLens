import { useSearchParams } from 'react-router-dom';

const KEYS = ['campaign_id', 'region', 'customer_segment'];

// Filters live in the URL so they survive navigation and can be bookmarked.
export function useFilters() {
  const [search, setSearch] = useSearchParams();
  const filters = Object.fromEntries(KEYS.map((k) => [k, search.get(k) || '']));
  const setFilter = (name, value) => {
    const next = new URLSearchParams(search);
    if (value) next.set(name, value);
    else next.delete(name);
    setSearch(next);
  };
  const reset = () => setSearch(new URLSearchParams());
  return { filters, setFilter, reset };
}
