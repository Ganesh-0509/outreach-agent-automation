import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, ExternalLink } from 'lucide-react';
import ScoreBadge from '../components/ScoreBadge';

interface Prospect {
  id: number;
  company_name: string;
  company_url: string;
  contact_name: string;
  created_at: string;
  latest_dm_score: number | null;
  latest_email_score: number | null;
  latest_status: string | null;
}

export default function Prospects() {
  const navigate = useNavigate();
  const [prospects, setProspects] = useState<Prospect[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');

  useEffect(() => {
    async function fetchProspects() {
      try {
        const res = await fetch('/api/prospects');
        if (!res.ok) throw new Error('Failed to fetch prospects');
        const data = await res.json();
        setProspects(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'An error occurred');
      } finally {
        setLoading(false);
      }
    }

    fetchProspects();
  }, []);

  const filtered = prospects.filter(
    (p) =>
      p.company_name.toLowerCase().includes(search.toLowerCase()) ||
      p.contact_name.toLowerCase().includes(search.toLowerCase())
  );

  const statusColors: Record<string, string> = {
    draft: 'bg-slate-500/20 text-slate-400',
    approved: 'bg-emerald-500/20 text-emerald-400',
    rejected: 'bg-red-500/20 text-red-400',
    sent: 'bg-blue-500/20 text-blue-400',
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-400"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-xl border border-red-500/20 bg-red-500/10 p-6 text-center">
        <p className="text-red-400 font-medium">Error loading prospects</p>
        <p className="text-sm text-red-400/70 mt-1">{error}</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Prospects</h1>
          <p className="text-slate-400 mt-1">{prospects.length} total prospects</p>
        </div>
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
          <input
            type="text"
            placeholder="Search prospects..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-10 pr-4 py-2 bg-slate-800 border border-slate-700 rounded-lg text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/25 w-72"
          />
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="bg-slate-900/80">
              <th className="text-left px-5 py-3.5 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                Company
              </th>
              <th className="text-left px-5 py-3.5 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                Contact
              </th>
              <th className="text-left px-5 py-3.5 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                Status
              </th>
              <th className="text-left px-5 py-3.5 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                DM Score
              </th>
              <th className="text-left px-5 py-3.5 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                Email Score
              </th>
              <th className="text-left px-5 py-3.5 text-xs font-semibold text-slate-500 uppercase tracking-wider">
                Created
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/50">
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-5 py-12 text-center text-slate-500">
                  {search ? 'No prospects match your search' : 'No prospects yet'}
                </td>
              </tr>
            ) : (
              filtered.map((prospect) => (
                <tr
                  key={prospect.id}
                  onClick={() => navigate(`/prospects/${prospect.id}`)}
                  className="hover:bg-slate-800/40 cursor-pointer transition-colors"
                >
                  <td className="px-5 py-4">
                    <div>
                      <p className="text-sm font-medium text-slate-200">
                        {prospect.company_name}
                      </p>
                      <a
                        href={prospect.company_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        onClick={(e) => e.stopPropagation()}
                        className="text-xs text-slate-500 hover:text-emerald-400 flex items-center gap-1 mt-0.5"
                      >
                        {prospect.company_url}
                        <ExternalLink className="w-3 h-3" />
                      </a>
                    </div>
                  </td>
                  <td className="px-5 py-4 text-sm text-slate-300">
                    {prospect.contact_name}
                  </td>
                  <td className="px-5 py-4">
                    {prospect.latest_status ? (
                      <span
                        className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                          statusColors[prospect.latest_status] || statusColors.draft
                        }`}
                      >
                        {prospect.latest_status}
                      </span>
                    ) : (
                      <span className="text-xs text-slate-600">-</span>
                    )}
                  </td>
                  <td className="px-5 py-4">
                    <ScoreBadge score={prospect.latest_dm_score} />
                  </td>
                  <td className="px-5 py-4">
                    <ScoreBadge score={prospect.latest_email_score} />
                  </td>
                  <td className="px-5 py-4 text-sm text-slate-500">
                    {new Date(prospect.created_at).toLocaleDateString()}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
