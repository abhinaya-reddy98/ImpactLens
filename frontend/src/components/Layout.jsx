import { NavLink, Outlet, useLocation } from 'react-router-dom';
import FilterBar from './FilterBar.jsx';

const PAGES = [
  ['/', 'Executive Overview'],
  ['/campaigns', 'Campaign Performance'],
  ['/segments', 'Customer Segmentation'],
  ['/trends', 'Consumption Trends'],
  ['/insights', 'Campaign Insights'],
];

export default function Layout() {
  const { search } = useLocation();
  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <strong>ImpactLens</strong>
          <span className="muted">Utility campaign evaluation · simulated data, 2025</span>
        </div>
        <nav>
          {PAGES.map(([to, label]) => (
            <NavLink key={to} to={{ pathname: to, search }} end={to === '/'}>{label}</NavLink>
          ))}
        </nav>
      </header>
      <main>
        <FilterBar />
        <Outlet />
      </main>
    </div>
  );
}
