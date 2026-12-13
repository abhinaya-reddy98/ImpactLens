export function Loading() {
  return (
    <div className="state" role="status">
      <span className="spinner" aria-hidden="true" /> Loading…
    </div>
  );
}

export function ErrorMessage({ message, onRetry }) {
  return (
    <div className="state state-error" role="alert">
      <strong>Something went wrong.</strong> {message}
      {onRetry && <button type="button" onClick={onRetry}>Try again</button>}
    </div>
  );
}

export function Empty({ children = 'No data matches the current filters.' }) {
  return <div className="state">{children}</div>;
}

// Renders loading / error / empty states, then the children with the data.
export function Async({ result, isEmpty, empty, children }) {
  const { data, error, loading, reload } = result;
  if (error) return <ErrorMessage message={error} onRetry={reload} />;
  if (!data) return loading ? <Loading /> : <Empty />;
  if (isEmpty?.(data)) return <Empty>{empty}</Empty>;
  return <div className={loading ? 'stale' : undefined}>{children(data)}</div>;
}
