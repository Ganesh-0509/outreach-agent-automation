import { Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import Prospects from './pages/Prospects';
import ProspectDetail from './pages/ProspectDetail';
import NewOutreach from './pages/NewOutreach';
import Batch from './pages/Batch';
import Review from './pages/Review';
import Library from './pages/Library';

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/prospects" element={<Prospects />} />
        <Route path="/prospects/:id" element={<ProspectDetail />} />
        <Route path="/outreach/new" element={<NewOutreach />} />
        <Route path="/batch" element={<Batch />} />
        <Route path="/review" element={<Review />} />
        <Route path="/library" element={<Library />} />
      </Route>
    </Routes>
  );
}
