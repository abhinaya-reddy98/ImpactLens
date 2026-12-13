// Recharts wrappers. Every chart has axis titles with units and a hover tooltip.
import {
  Bar, BarChart, CartesianGrid, Cell, ErrorBar, LabelList, Legend, Line, LineChart,
  ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts';
import { monthLabel, num } from './format.js';

export const COLORS = {
  treatment: 'var(--series-1)',
  control: 'var(--series-2)',
  before: 'var(--series-muted)',
  after: 'var(--series-1)',
  single: 'var(--series-1)',
  weak: 'var(--series-muted)',
};

const tick = { fill: 'var(--text-secondary)', fontSize: 12 };
const axisTitle = (value, vertical) => ({
  value,
  angle: vertical ? -90 : 0,
  position: vertical ? 'insideLeft' : 'insideBottom',
  offset: vertical ? 4 : -2,
  style: { fill: 'var(--text-secondary)', fontSize: 12, textAnchor: 'middle' },
});
const tooltip = (digits) => ({
  contentStyle: { background: 'var(--surface)', border: '1px solid var(--border)', borderRadius: 8, color: 'var(--text)' },
  itemStyle: { color: 'var(--text)' },
  cursor: { fill: 'var(--hover)', stroke: 'var(--border)' },
  formatter: (value, name) => [num(value, digits), name],
});
const legend = { verticalAlign: 'top', height: 30, formatter: (v) => <span className="legend-text">{v}</span> };
const margin = { top: 8, right: 24, bottom: 20, left: 12 };
const grid = <CartesianGrid stroke="var(--grid)" vertical={false} />;

export function TrendLines({ data, series, startMonth, yLabel = 'Average kWh per customer', height = 320 }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={margin}>
        {grid}
        <XAxis dataKey="month" tickFormatter={monthLabel} tick={tick} label={axisTitle('Month')} height={42} />
        <YAxis tick={tick} domain={['auto', 'auto']} width={66} label={axisTitle(yLabel, true)} />
        <Tooltip {...tooltip(1)} labelFormatter={monthLabel} />
        {series.length > 1 && <Legend {...legend} />}
        {startMonth && (
          <ReferenceLine x={startMonth} stroke="var(--text-secondary)" strokeDasharray="4 4"
            label={{ value: 'Campaign start', fill: 'var(--text-secondary)', fontSize: 11, position: 'insideTopLeft' }} />
        )}
        {series.map((s) => (
          <Line key={s.key} dataKey={s.key} name={s.name} stroke={s.color} strokeWidth={2}
            dot={{ r: 3, fill: s.color }} isAnimationActive={false} />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}

export function GroupedBars({ data, xKey, series, yLabel, xLabel, height = 300, digits = 1 }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={margin} barGap={2}>
        {grid}
        <XAxis dataKey={xKey} tick={tick} interval={0} label={axisTitle(xLabel)} height={42} />
        <YAxis tick={tick} width={66} label={axisTitle(yLabel, true)} />
        <Tooltip {...tooltip(digits)} />
        {series.length > 1 && <Legend {...legend} />}
        {series.map((s) => (
          <Bar key={s.key} dataKey={s.key} name={s.name} fill={s.color} radius={[4, 4, 0, 0]}
            maxBarSize={48} isAnimationActive={false} />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}

// Horizontal bars; optional 95% interval whiskers and grey "not proven" bars.
export function RankBars({ data, labelKey, valueKey, name, xLabel, ci = false, isWeak, digits = 1 }) {
  const rows = data.map((d) => ({
    ...d,
    interval: ci && d.ci_low_kwh != null ? [d[valueKey] - d.ci_low_kwh, d.ci_high_kwh - d[valueKey]] : undefined,
  }));
  return (
    <ResponsiveContainer width="100%" height={Math.max(170, rows.length * 46 + 70)}>
      <BarChart data={rows} layout="vertical" margin={{ ...margin, right: 48 }}>
        <CartesianGrid stroke="var(--grid)" horizontal={false} />
        <XAxis type="number" tick={tick} label={axisTitle(xLabel)} height={42} />
        <YAxis type="category" dataKey={labelKey} tick={tick} width={150} interval={0} />
        <Tooltip {...tooltip(digits)} />
        <ReferenceLine x={0} stroke="var(--text-secondary)" />
        <Bar dataKey={valueKey} name={name} fill={COLORS.single} radius={[0, 4, 4, 0]} barSize={20}
          isAnimationActive={false}>
          {rows.map((r) => <Cell key={r[labelKey]} fill={isWeak?.(r) ? COLORS.weak : COLORS.single} />)}
          {ci && <ErrorBar dataKey="interval" direction="x" stroke="var(--text)" width={5} strokeWidth={1.5} />}
          {!ci && (
            <LabelList dataKey={valueKey} position="right" formatter={(v) => num(v, digits)}
              style={{ fill: 'var(--text)', fontSize: 12 }} />
          )}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
