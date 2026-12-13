import { Card } from '../components/Cards.jsx';
import { Async } from '../components/States.jsx';
import { useApi } from '../hooks/useApi.js';
import { useFilters } from '../hooks/useFilters.js';
import { buildUrl } from '../services/api.js';

const GROUPS = [
  ['best', 'Best-performing campaigns'],
  ['segment', 'Segments responding most strongly'],
  ['weak', 'Campaigns with weak results'],
  ['method', 'Reading the numbers'],
  ['caution', 'Cautions'],
];

export default function Insights() {
  const { filters } = useFilters();
  const insights = useApi('/api/analytics/insights', filters);
  const options = useApi('/api/filters');
  const scope = { region: filters.region, customer_segment: filters.customer_segment };
  return (
    <>
      <h1>Campaign Insights</h1>
      <Async result={insights} isEmpty={(d) => !d.insights.length}>
        {(d) => GROUPS.map(([category, title]) => {
          const items = d.insights.filter((i) => i.category === category);
          if (!items.length) return null;
          return (
            <Card key={category} title={title}>
              <ul className="insights">
                {items.map((i) => (
                  <li key={i.title} className={`insight insight-${category}`}>
                    <h3>{i.title}</h3>
                    <p>{i.detail}</p>
                  </li>
                ))}
              </ul>
            </Card>
          );
        })}
      </Async>
      <Card title="Download campaign reports" subtitle="Markdown reports with results, method and caveats (region and segment filters apply).">
        <Async result={options}>
          {(d) => (
            <ul className="downloads">
              {d.campaigns.filter((c) => !filters.campaign_id || c.campaign_id === filters.campaign_id).map((c) => (
                <li key={c.campaign_id}>
                  <a href={buildUrl(`/api/reports/campaign/${c.campaign_id}`, { ...scope, format: 'markdown' })} download>{c.campaign_name}</a>
                </li>
              ))}
            </ul>
          )}
        </Async>
      </Card>
    </>
  );
}
