import { Card, Stat, Table, Verdict } from '../components/Cards.jsx';
import { COLORS, RankBars, TrendLines } from '../components/Charts.jsx';
import { compact, kwh, num, pct, pValue, shortName } from '../components/format.js';
import { Async } from '../components/States.jsx';
import { useApi } from '../hooks/useApi.js';
import { useFilters } from '../hooks/useFilters.js';

export default function Overview() {
  const { filters } = useFilters();
  const overview = useApi('/api/analytics/overview', filters);
  const trends = useApi('/api/analytics/monthly-trends', filters);
  return (
    <>
      <h1>Executive Overview</h1>
      <Async result={overview} isEmpty={(d) => !d.total_customers}>
        {(d) => (
          <>
            <div className="stats">
              <Stat label="Total customers" value={num(d.total_customers)} note={`${d.excluded_customers} excluded (too few readings)`} />
              <Stat label="Total campaigns" value={num(d.total_campaigns)} />
              <Stat label="Participation rate" value={pct(d.participation_rate_pct)} note={`${num(d.participants)} participants`} />
              <Stat label="Average energy savings" value={pct(d.avg_savings_pct)} note={`${kwh(d.avg_savings_kwh_per_month)} per participant per month`} />
              <Stat label="Estimated total savings" value={`${compact(d.total_savings_kwh)} kWh`} note={`${compact(d.proven_savings_kwh)} kWh from statistically proven campaigns`} />
              <Stat label="Effective campaigns" value={`${d.verdict_counts.Effective || 0} of ${d.total_campaigns}`} note="Significant and at least 2% savings" />
            </div>
            <Card title="Estimated savings by campaign" subtitle="Difference-in-Differences, kWh per participant per month. Grey = not statistically proven.">
              <RankBars data={d.campaigns.map((c) => ({ ...c, label: shortName(c.campaign_name) }))} labelKey="label"
                valueKey="savings_kwh" name="Saving (kWh/month)" xLabel="kWh saved per participant per month"
                isWeak={(r) => !r.proven_savings} />
            </Card>
            <Card title="Campaign effectiveness indicators">
              <Table rows={d.campaigns} rowKey={(r) => r.campaign_id} columns={[
                { label: 'Campaign', text: true, render: (r) => r.campaign_name },
                { label: 'Verdict', text: true, render: (r) => <Verdict value={r.verdict} /> },
                { label: 'Savings', render: (r) => pct(r.savings_pct) },
                { label: 'Adjusted p', render: (r) => pValue(r.p_value_adjusted) },
                { label: 'Participation', render: (r) => pct(r.participation_rate_pct) },
                { label: 'Total kWh saved', render: (r) => num(r.total_savings_kwh) },
              ]} />
            </Card>
          </>
        )}
      </Async>
      <Card title="Monthly electricity consumption" subtitle="Average per customer, all customers matching the filters">
        <Async result={trends} isEmpty={(d) => !d.months.length}>
          {(d) => <TrendLines data={d.months} startMonth={d.campaign_start_month}
            series={[{ key: 'overall', name: 'All customers', color: COLORS.single }]} />}
        </Async>
      </Card>
    </>
  );
}
