import { Route, Routes } from 'react-router-dom';
import Layout from './components/Layout.jsx';
import Campaigns from './pages/Campaigns.jsx';
import Insights from './pages/Insights.jsx';
import Overview from './pages/Overview.jsx';
import Segments from './pages/Segments.jsx';
import Trends from './pages/Trends.jsx';

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Overview />} />
        <Route path="campaigns" element={<Campaigns />} />
        <Route path="segments" element={<Segments />} />
        <Route path="trends" element={<Trends />} />
        <Route path="insights" element={<Insights />} />
        <Route path="*" element={<Overview />} />
      </Route>
    </Routes>
  );
}
