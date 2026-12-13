import { useState } from 'react';
import { Card, Table } from '../components/Cards.jsx';
import { COLORS, GroupedBars, RankBars } from '../components/Charts.jsx';
import { num, pct } from '../components/format.js';
import { Async, Empty, ErrorMessage } from '../components/States.jsx';
import { useApi } from '../hooks/useApi.js';
import { useFilters } from '../hooks/useFilters.js';
import { postJson } from '../services/api.js';

export default function Segments() {
  const { filters } = useFilters();
  const report = useApi('/api/analytics/customer-segments', filters);
  const [clusters, setClusters] = useState(5);
  const [run, setRun] = useState({ busy: false, message: '', error: '' });

  const rerun = async () => {
    setRun({ busy: true, message: '', error: '' });
    try {
      const r = await postJson('/api/analytics/run-segmentation', { n_clusters: clusters });
      setRun({ busy: false, error: '', message: `Segmented ${num(r.customers_segmented)} customers. Silhouette score ${r.silhouette_score.toFixed(2)} (closer to 1 means better separated).` });
      report.reload();
    } catch (error) {
      setRun({ busy: false, message: '', error: error.message });
    }
  };

  const controls = (
    <div className="controls">
      <label>
        Clusters
        <select value={clusters} onChange={(e) => setClusters(Number(e.target.value))}>
          {[3, 4, 5, 6].map((k) => <option key={k} value={k}>{k}</option>)}
        </select>
      </label>
      <button type="button" onClick={rerun} disabled={run.busy}>{run.busy ? 'Running…' : 'Run segmentation'}</button>
    </div>
  );

  return (
    <>
      <h1>Customer Segmentation</h1>
      <Card title="Behavioural segments (K-Means)" subtitle="Built from average and historical consumption, variability, household size and campaign response. Labels come from each cluster's own characteristics." actions={controls}>
        {run.message && <p className="success" role="status">{run.message}</p>}
        {run.error && <ErrorMessage message={run.error} />}
      </Card>
      <Async result={report} isEmpty={(d) => !d.profile_segments.length}>
        {(d) => (
          <>
            {d.behavioural_segments.length === 0 ? <Empty>No segmentation yet. Use “Run segmentation” above.</Empty> : (
              <>
                <div className="grid-2">
                  <Card title="Customer segment distribution" subtitle="Number of customers in each behavioural segment">
                    <RankBars data={d.behavioural_segments} labelKey="segment_label" valueKey="customers" name="Customers" xLabel="Customers" digits={0} />
                  </Card>
                  <Card title="Average consumption by segment">
                    <RankBars data={d.behavioural_segments} labelKey="segment_label" valueKey="avg_consumption_kwh" name="Average kWh per month" xLabel="kWh per month" />
                  </Card>
                </div>
                <Card title="Participant response by behavioural segment" subtitle="Change relative to each campaign's control group. Positive = saved.">
                  <RankBars data={d.behavioural_segments.filter((s) => s.avg_response_pct != null)} labelKey="segment_label" valueKey="avg_response_pct" name="Response (%)" xLabel="% saved vs control" />
                  <p className="note">Descriptive only: response is one of the clustering inputs, so a cluster can have a high response by construction. Use the customer-segment chart below to judge who responds best.</p>
                  <Table rows={d.behavioural_segments} rowKey={(r) => r.segment_label} columns={[
                    { label: 'Segment', text: true, render: (r) => r.segment_label },
                    { label: 'Customers', render: (r) => num(r.customers) },
                    { label: 'Participants', render: (r) => num(r.participants) },
                    { label: 'Avg kWh', render: (r) => num(r.avg_consumption_kwh, 1) },
                    { label: 'Variability (CV)', render: (r) => num(r.avg_variability, 2) },
                    { label: 'Household size', render: (r) => num(r.avg_household_size, 1) },
                    { label: 'Response', render: (r) => pct(r.avg_response_pct) },
                  ]} />
                </Card>
              </>
            )}
            <Card title="Energy-saving response by customer segment" subtitle="Segments known before the campaign. DiD computed per campaign, then averaged by participant count. Whiskers: 95% interval.">
              <RankBars data={d.profile_segments.filter((s) => s.sufficient_data)} labelKey="segment" valueKey="savings_kwh" name="Saving (kWh/month)" xLabel="kWh saved per participant per month" ci isWeak={(r) => r.ci_low_kwh <= 0} />
            </Card>
            <Card title="Segment comparison">
              <GroupedBars data={d.profile_segments} xKey="segment" xLabel="Customer segment" yLabel="Average kWh per month"
                series={[{ key: 'avg_consumption_kwh', name: 'Average kWh per month', color: COLORS.single }]} />
              <Table rows={d.profile_segments} rowKey={(r) => r.segment} columns={[
                { label: 'Customer segment', text: true, render: (r) => r.segment },
                { label: 'Customers', render: (r) => num(r.customers) },
                { label: 'Participation', render: (r) => pct(r.participation_rate_pct) },
                { label: 'Avg kWh', render: (r) => num(r.avg_consumption_kwh, 1) },
                { label: 'Saving kWh/mo', render: (r) => num(r.savings_kwh, 1) },
                { label: 'Saving %', render: (r) => pct(r.savings_pct) },
              ]} />
            </Card>
          </>
        )}
      </Async>
    </>
  );
}
