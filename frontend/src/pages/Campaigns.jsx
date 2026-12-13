import { useState } from 'react';
import { Card, Stat, Table, Verdict } from '../components/Cards.jsx';
import { COLORS, GroupedBars, RankBars, TrendLines } from '../components/Charts.jsx';
import { kwh, num, pct, pValue, shortName } from '../components/format.js';
import { Async, ErrorMessage } from '../components/States.jsx';
import { useApi } from '../hooks/useApi.js';
import { useFilters } from '../hooks/useFilters.js';
import { postJson } from '../services/api.js';

export default function Campaigns() {
  const { filters, setFilter } = useFilters();
  const { region, customer_segment } = filters;
  const scope = { region, customer_segment };
  const ranking = useApi('/api/analytics/campaign-ranking', scope);
  const selected = filters.campaign_id || ranking.data?.[0]?.campaign_id;
  const comparison = useApi(selected ? `/api/campaigns/${selected}/comparison` : null, scope);
  const detail = useApi(selected ? `/api/campaigns/${selected}/evaluation` : null, scope);
  const [run, setRun] = useState({ busy: false, message: '', error: '' });

  const rerun = async () => {
    setRun({ busy: true, message: '', error: '' });
    try {
      const rows = await postJson('/api/analytics/run-evaluation');
      setRun({ busy: false, message: `Saved ${rows.length} evaluations (all customers).`, error: '' });
      ranking.reload();
    } catch (error) {
      setRun({ busy: false, message: '', error: error.message });
    }
  };

  return (
    <>
      <h1>Campaign Performance</h1>
      <Async result={ranking} isEmpty={(d) => !d.length}>
        {(rows) => {
          const labelled = rows.map((r) => ({ ...r, label: shortName(r.campaign_name) }));
          return (
            <>
              <Card title="Campaign ranking" subtitle="Score rewards proven savings, the cautious (lower-bound) estimate, % reduction, participation and consistency across segments. Select a row for detail."
                actions={<button type="button" onClick={rerun} disabled={run.busy}>{run.busy ? 'Running…' : 'Run and save evaluation'}</button>}>
                {run.message && <p className="success" role="status">{run.message}</p>}
                {run.error && <ErrorMessage message={run.error} />}
                <Table rows={rows} rowKey={(r) => r.campaign_id} highlight={(r) => r.campaign_id === selected} columns={[
                  { label: '#', render: (r) => r.rank },
                  { label: 'Campaign', text: true, render: (r) => <button type="button" className="link" onClick={() => setFilter('campaign_id', r.campaign_id)}>{r.campaign_name}</button> },
                  { label: 'Score', render: (r) => num(r.score, 1) },
                  { label: 'Saving kWh/mo', render: (r) => num(r.savings_kwh, 1) },
                  { label: '95% interval', render: (r) => (r.ci_low_kwh == null ? '—' : `${num(r.ci_low_kwh, 1)} to ${num(r.ci_high_kwh, 1)}`) },
                  { label: 'Saving %', render: (r) => pct(r.savings_pct) },
                  { label: 'Participants', render: (r) => num(r.participants) },
                  { label: 'Verdict', text: true, render: (r) => <Verdict value={r.verdict} /> },
                ]} />
              </Card>
              <div className="grid-2">
                <Card title="Savings with 95% confidence interval" subtitle="An interval crossing zero means the effect is not established.">
                  <RankBars data={labelled} labelKey="label" valueKey="savings_kwh" name="Saving (kWh/month)"
                    xLabel="kWh per participant per month" ci isWeak={(r) => !r.proven_savings} />
                </Card>
                <Card title="Participants: before and after" subtitle="Raw figures include seasonal change, so they can mislead on their own.">
                  <GroupedBars data={rows.map((r) => ({ ...r, label: r.campaign_type.replace(' Replacement', '').replace(' Reduction', '').replace('Smart ', '') }))} xKey="label" xLabel="Campaign"
                    yLabel="Average kWh per month"
                    series={[{ key: 'pre_kwh', name: 'Before', color: COLORS.before }, { key: 'post_kwh', name: 'After', color: COLORS.after }]} />
                </Card>
              </div>
            </>
          );
        }}
      </Async>

      <Async result={comparison}>
        {(d) => (
          <>
            <h2 className="section">Treatment vs control: {d.campaign.campaign_name} <Verdict value={d.verdict} /></h2>
            <div className="grid-2">
              <Card title="Before and after, by group" subtitle={`Campaign started ${d.campaign.start_date}`}>
                <GroupedBars data={d.groups} xKey="group" xLabel="Group" yLabel="Average kWh per month"
                  series={[{ key: 'pre', name: 'Before', color: COLORS.before }, { key: 'post', name: 'After', color: COLORS.after }]} />
              </Card>
              <Card title="Monthly trend by group" subtitle="Similar movement before the start supports the DiD assumption.">
                <TrendLines data={d.monthly} startMonth={d.campaign_start_month} height={300}
                  series={[{ key: 'treatment', name: 'Treatment', color: COLORS.treatment }, { key: 'control', name: 'Control', color: COLORS.control }]} />
              </Card>
            </div>
          </>
        )}
      </Async>

      <Async result={detail}>
        {({ evaluation: e, segment_effects: segments, parallel_trends: trend }) => (
          <>
            <Card title="Difference-in-Differences result" subtitle="(Treatment after − before) − (Control after − before). A negative value means energy was saved.">
              <div className="formula">
                ({num(e.treatment.post.mean, 1)} − {num(e.treatment.pre.mean, 1)}) − ({num(e.control.post.mean, 1)} − {num(e.control.pre.mean, 1)}) = <strong>{kwh(e.did_kwh)}</strong>
              </div>
              <div className="stats">
                <Stat label="Estimated saving" value={pct(e.savings_pct)} note={`${kwh(e.savings_kwh)} per month`} />
                <Stat label="Adjusted p-value (Welch)" value={pValue(e.p_value_adjusted)} note={`Mann–Whitney p ${pValue(e.mann_whitney_p_value)}`} />
                <Stat label="Effect size (Cohen's d)" value={num(e.cohens_d, 2)} note="Size relative to customer-to-customer variation" />
                <Stat label="Pre-trend check" value={trend.looks_parallel == null ? '—' : trend.looks_parallel ? 'Parallel' : 'Diverging'} note={`p = ${pValue(trend.p_value)}`} />
              </div>
              <p>{e.explanation}</p>
              <Table rows={[['Treatment', e.treatment, e.paired_treatment], ['Control', e.control, e.paired_control]]} rowKey={(r) => r[0]} columns={[
                { label: 'Group', text: true, render: (r) => r[0] },
                { label: 'Customers', render: (r) => num(r[1].customers) },
                { label: 'Mean before / after', render: (r) => `${num(r[1].pre.mean, 1)} / ${num(r[1].post.mean, 1)}` },
                { label: 'Median before / after', render: (r) => `${num(r[1].pre.median, 1)} / ${num(r[1].post.median, 1)}` },
                { label: 'SD before / after', render: (r) => `${num(r[1].pre.std, 1)} / ${num(r[1].post.std, 1)}` },
                { label: '95% CI of after mean', render: (r) => `${num(r[1].post.ci_low, 1)} to ${num(r[1].post.ci_high, 1)}` },
                { label: 'Paired t p', render: (r) => pValue(r[2].paired_t_p_value) },
              ]} />
              <p className="muted">
                Baseline difference (treatment − control): {kwh(e.baseline_test.difference)}, p = {pValue(e.baseline_test.p_value)}.
                Post-period difference: {kwh(e.post_test.difference)}, p = {pValue(e.post_test.p_value)}.
                Paired tests show that usage changed, not why: season affects both groups.
              </p>
            </Card>
            <Card title="Segment-level campaign effectiveness" subtitle="Saving within each customer segment for the selected campaign. Small groups are left blank.">
              <RankBars data={segments.filter((s) => s.sufficient_data)} labelKey="segment" valueKey="savings_kwh"
                name="Saving (kWh/month)" xLabel="kWh per participant per month" ci isWeak={(r) => r.ci_low_kwh <= 0} />
              <p className="muted">Grey bars: the 95% interval includes zero. Segment results are exploratory (no multiple-test correction).</p>
            </Card>
          </>
        )}
      </Async>
    </>
  );
}
