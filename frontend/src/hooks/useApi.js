import { useCallback, useEffect, useState } from 'react';
import { getJson } from '../services/api.js';

// GET with loading/error state; stale requests are aborted when inputs change.
export function useApi(path, params = {}) {
  const [state, setState] = useState({ data: null, error: null, loading: Boolean(path) });
  const [version, setVersion] = useState(0);
  const key = `${path}|${JSON.stringify(params)}`;

  useEffect(() => {
    if (!path) {
      setState({ data: null, error: null, loading: false });
      return undefined;
    }
    const controller = new AbortController();
    setState((previous) => ({ ...previous, error: null, loading: true }));
    getJson(path, params, controller.signal)
      .then((data) => setState({ data, error: null, loading: false }))
      .catch((error) => {
        if (error.name !== 'AbortError') setState({ data: null, error: error.message, loading: false });
      });
    return () => controller.abort();
    // `key` captures path and params by value
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, version]);

  const reload = useCallback(() => setVersion((v) => v + 1), []);
  return { ...state, reload };
}
