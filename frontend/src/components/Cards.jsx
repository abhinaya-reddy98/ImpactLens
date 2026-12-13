export function Card({ title, subtitle, actions, children }) {
  return (
    <section className="card">
      <header className="card-head">
        <div>
          <h2>{title}</h2>
          {subtitle && <p className="muted">{subtitle}</p>}
        </div>
        {actions}
      </header>
      {children}
    </section>
  );
}

export function Stat({ label, value, note }) {
  return (
    <div className="stat">
      <span className="stat-label">{label}</span>
      <span className="stat-value">{value}</span>
      {note && <span className="muted">{note}</span>}
    </div>
  );
}

const VERDICTS = {
  Effective: ['good', '✓'],
  'Significant but small': ['warn', '≈'],
  Inconclusive: ['neutral', '?'],
  Adverse: ['bad', '✕'],
  'Insufficient data': ['neutral', '…'],
};

export function Verdict({ value }) {
  const [tone, icon] = VERDICTS[value] || VERDICTS.Inconclusive;
  return (
    <span className={`badge badge-${tone}`}>
      <span aria-hidden="true">{icon}</span> {value}
    </span>
  );
}

export function Table({ columns, rows, rowKey, highlight }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>{columns.map((c) => <th key={c.label} className={c.text ? 'text' : ''}>{c.label}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={rowKey(row)} className={highlight?.(row) ? 'selected' : ''}>
              {columns.map((c) => <td key={c.label} className={c.text ? 'text' : ''}>{c.render(row)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
