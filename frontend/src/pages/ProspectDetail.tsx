import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, ExternalLink, Building2, User, FileText } from 'lucide-react';
import MessageCard, { Message } from '../components/MessageCard';
import ScoreBadge from '../components/ScoreBadge';

interface ProspectDetail {
  id: number;
  company_name: string;
  company_url: string;
  contact_name: string;
  contact_role: string;
  notes: string;
  messages: Message[];
}

export default function ProspectDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [prospect, setProspect] = useState<ProspectDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchProspect() {
      try {
        const res = await fetch(`/api/prospects/${id}`);
        if (!res.ok) throw new Error('Failed to fetch prospect');
        const data = await res.json();
        setProspect(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'An error occurred');
      } finally {
        setLoading(false);
      }
    }

    fetchProspect();
  }, [id]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-400"></div>
      </div>
    );
  }

  if (error || !prospect) {
    return (
      <div className="rounded-xl border border-red-500/20 bg-red-500/10 p-6 text-center">
        <p className="text-red-400 font-medium">Error loading prospect</p>
        <p className="text-sm text-red-400/70 mt-1">{error || 'Prospect not found'}</p>
        <button
          onClick={() => navigate('/prospects')}
          className="mt-4 px-4 py-2 text-sm bg-slate-800 rounded-lg text-slate-300 hover:bg-slate-700"
        >
          Back to Prospects
        </button>
      </div>
    );
  }

  const bestDm = prospect.messages.reduce(
    (best, m) => (m.dm_score && m.dm_score > (best ?? 0) ? m.dm_score : best),
    null as number | null
  );
  const bestEmail = prospect.messages.reduce(
    (best, m) => (m.email_score && m.email_score > (best ?? 0) ? m.email_score : best),
    null as number | null
  );

  return (
    <div className="space-y-6">
      <button
        onClick={() => navigate('/prospects')}
        className="flex items-center gap-2 text-sm text-slate-400 hover:text-slate-200 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" />
        Back to Prospects
      </button>

      <div className="rounded-xl border border-slate-800 bg-slate-900/50 overflow-hidden">
        <div className="px-6 py-5 border-b border-slate-800/50">
          <div className="flex items-start justify-between">
            <div>
              <h1 className="text-2xl font-bold text-slate-100">{prospect.company_name}</h1>
              <a
                href={prospect.company_url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm text-slate-500 hover:text-emerald-400 flex items-center gap-1 mt-1"
              >
                {prospect.company_url}
                <ExternalLink className="w-3.5 h-3.5" />
              </a>
            </div>
            <div className="flex items-center gap-2">
              <ScoreBadge score={bestDm} label="Best DM" />
              <ScoreBadge score={bestEmail} label="Best Email" />
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-0 md:gap-0 divide-y md:divide-y-0 md:divide-x divide-slate-800/50">
          <div className="px-6 py-4 flex items-center gap-3">
            <User className="w-5 h-5 text-slate-500" />
            <div>
              <p className="text-xs text-slate-500">Contact</p>
              <p className="text-sm font-medium text-slate-200">{prospect.contact_name}</p>
            </div>
          </div>
          <div className="px-6 py-4 flex items-center gap-3">
            <Building2 className="w-5 h-5 text-slate-500" />
            <div>
              <p className="text-xs text-slate-500">Role</p>
              <p className="text-sm font-medium text-slate-200">
                {prospect.contact_role || 'Not specified'}
              </p>
            </div>
          </div>
          <div className="px-6 py-4 flex items-center gap-3">
            <FileText className="w-5 h-5 text-slate-500" />
            <div>
              <p className="text-xs text-slate-500">Messages</p>
              <p className="text-sm font-medium text-slate-200">{prospect.messages.length}</p>
            </div>
          </div>
        </div>

        {prospect.notes && (
          <div className="px-6 py-4 border-t border-slate-800/50">
            <p className="text-xs text-slate-500 uppercase tracking-wider mb-2 font-semibold">Notes</p>
            <p className="text-sm text-slate-300 whitespace-pre-wrap">{prospect.notes}</p>
          </div>
        )}
      </div>

      <div>
        <h2 className="text-lg font-semibold text-slate-200 mb-4">Messages</h2>
        {prospect.messages.length === 0 ? (
          <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-8 text-center">
            <p className="text-slate-400">No messages generated yet</p>
            <button
              onClick={() => navigate('/outreach/new')}
              className="mt-3 px-4 py-2 text-sm bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 rounded-lg hover:bg-emerald-500/20 transition-colors"
            >
              Run Outreach
            </button>
          </div>
        ) : (
          <div className="space-y-4">
            {prospect.messages.map((msg) => (
              <MessageCard key={msg.id} message={msg} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
