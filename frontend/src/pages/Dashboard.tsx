import { useEffect, useState } from 'react';
import { Users, MessageSquare, CheckCircle, TrendingUp, Mail } from 'lucide-react';
import StatsCard from '../components/StatsCard';
import MessageCard, { Message } from '../components/MessageCard';

interface Stats {
  total_prospects: number;
  total_messages: number;
  approved_messages: number;
  avg_dm_score: number | null;
  avg_email_score: number | null;
}

export default function Dashboard() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [recentMessages, setRecentMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchData() {
      try {
        const [statsRes, messagesRes] = await Promise.all([
          fetch('/api/stats'),
          fetch('/api/messages?status=draft'),
        ]);

        if (!statsRes.ok) throw new Error('Failed to fetch stats');
        if (!messagesRes.ok) throw new Error('Failed to fetch messages');

        const statsData = await statsRes.json();
        const messagesData = await messagesRes.json();

        setStats(statsData);
        setRecentMessages(messagesData.slice(0, 5));
      } catch (err) {
        setError(err instanceof Error ? err.message : 'An error occurred');
      } finally {
        setLoading(false);
      }
    }

    fetchData();
  }, []);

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
        <p className="text-red-400 font-medium">Error loading dashboard</p>
        <p className="text-sm text-red-400/70 mt-1">{error}</p>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Dashboard</h1>
        <p className="text-slate-400 mt-1">Overview of your outreach performance</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        <StatsCard
          title="Total Prospects"
          value={stats?.total_prospects ?? 0}
          icon={<Users className="w-5 h-5" />}
          color="blue"
        />
        <StatsCard
          title="Total Messages"
          value={stats?.total_messages ?? 0}
          icon={<MessageSquare className="w-5 h-5" />}
          color="purple"
        />
        <StatsCard
          title="Approved"
          value={stats?.approved_messages ?? 0}
          icon={<CheckCircle className="w-5 h-5" />}
          color="emerald"
        />
        <StatsCard
          title="Avg DM Score"
          value={stats?.avg_dm_score?.toFixed(1) ?? 'N/A'}
          icon={<TrendingUp className="w-5 h-5" />}
          color="amber"
        />
        <StatsCard
          title="Avg Email Score"
          value={stats?.avg_email_score?.toFixed(1) ?? 'N/A'}
          icon={<Mail className="w-5 h-5" />}
          color="cyan"
        />
      </div>

      <div>
        <h2 className="text-lg font-semibold text-slate-200 mb-4">Recent Draft Messages</h2>
        {recentMessages.length === 0 ? (
          <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-8 text-center">
            <MessageSquare className="w-10 h-10 text-slate-600 mx-auto mb-3" />
            <p className="text-slate-400">No draft messages yet</p>
            <p className="text-sm text-slate-500 mt-1">
              Run outreach to generate messages
            </p>
          </div>
        ) : (
          <div className="space-y-4">
            {recentMessages.map((msg) => (
              <MessageCard key={msg.id} message={msg} compact />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
