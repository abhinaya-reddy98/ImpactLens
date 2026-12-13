import { Card, Table } from '../components/Cards.jsx';
import { COLORS, GroupedBars, TrendLines } from '../components/Charts.jsx';
import { monthLabel, num } from '../components/format.js';
import { Async } from '../components/States.jsx';
import { useApi } from '../hooks/useApi.js';
import { useFilters } from '../hooks/useFilters.js';

export default function Trends() {
  const { filters } = useFilters();
  const trends = useApi('/api/analytics/monthly-trends', filters);
  return (
    <>
      <h1>Consumption Trends</h1>
      {!filters.campaign_id && (
        <p className="note">All campaigns are pooled here. They have different start dates and enrolment rates, so choose a campaign for a clean treatment-versus-control comparison.</p>
      )}
      <Async result={trends} isEmpty={(d) => !d.months.length}>
        {(d) => (
          <>
            <Card title="Treatment and control group trends" subtitle="Average monthly consumption per customer">
              <TrendLines data={d.months} startMonth={d.campaign_start_month} series={[
                { key: 'treatment', name: 'Treatment', color: COLORS.treatment },
                { key: 'control', name: 'Control', color: COLORS.control },
              ]} />
            </Card>
            <div className="grid-2">
              <Card title="Gap between groups over time" subtitle="Treatment minus control. A drop after launch indicates savings.">
                <TrendLines data={d.months} startMonth={d.campaign_start_month} yLabel="Difference (kWh)" height={280}
                  series={[{ key: 'gap', name: 'Treatment − control', color: COLORS.single }]} />
              </Card>
              <Card title="Seasonal consumption pattern" subtitle="Average per customer-month">
                <GroupedBars data={d.seasons} xKey="season" xLabel="Season" yLabel="Average kWh per month" height={280}
                  series={[{ key: 'avg_kwh', name: 'Average kWh', color: COLORS.single }]} />
              </Card>
            </div>
            <Card title="Month-by-month comparison">
              <Table rows={d.months} rowKey={(r) => r.month} columns={[
                { label: 'Month', text: true, render: (r) => monthLabel(r.month) },
                { label: 'All customers', render: (r) => num(r.overall, 1) },
                { label: 'Treatment', render: (r) => num(r.treatment, 1) },
                { label: 'Control', render: (r) => num(r.control, 1) },
                { label: 'Gap', render: (r) => num(r.gap, 1) },
                { label: 'Readings', render: (r) => num(r.readings) },
              ]} />
            </Card>
          </>
        )}
      </Async>
    </>
  );
}
