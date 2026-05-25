import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ClipboardCheck, Loader2, CheckCircle, XCircle } from 'lucide-react';
import MessageCard, { Message } from '../components/MessageCard';

export default function Review() {
  const navigate = useNavigate();
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [editingMessage, setEditingMessage] = useState<Message | null>(null);
  const [editForm, setEditForm] = useState({
    linkedin_dm: '',
    cold_email_subject: '',
    cold_email_body: '',
  });
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    fetchMessages();
  }, []);

  async function fetchMessages() {
    try {
      setLoading(true);
      const res = await fetch('/api/messages?status=draft');
      if (!res.ok) throw new Error('Failed to fetch messages');
      const data = await res.json();
      setMessages(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
    } finally {
      setLoading(false);
    }
  }

  async function handleApprove(id: number) {
    try {
      const res = await fetch(`/api/messages/${id}/approve`, { method: 'POST' });
      if (!res.ok) throw new Error('Failed to approve');
      setMessages((prev) => prev.filter((m) => m.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Approval failed');
    }
  }

  async function handleReject(id: number) {
    try {
      const res = await fetch(`/api/messages/${id}/reject`, { method: 'POST' });
      if (!res.ok) throw new Error('Failed to reject');
      setMessages((prev) => prev.filter((m) => m.id !== id));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Rejection failed');
    }
  }

  function handleEdit(message: Message) {
    setEditingMessage(message);
    setEditForm({
      linkedin_dm: message.linkedin_dm || '',
      cold_email_subject: message.cold_email_subject || '',
      cold_email_body: message.cold_email_body || '',
    });
  }

  async function handleSaveEdit() {
    if (!editingMessage) return;
    setSaving(true);

    try {
      const res = await fetch(`/api/messages/${editingMessage.id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(editForm),
      });

      if (!res.ok) throw new Error('Failed to update message');

      const updated = await res.json();
      setMessages((prev) =>
        prev.map((m) => (m.id === editingMessage.id ? { ...m, ...updated } : m))
      );
      setEditingMessage(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Update failed');
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-emerald-400"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Review Messages</h1>
          <p className="text-slate-400 mt-1">
            {messages.length} pending message{messages.length !== 1 ? 's' : ''} awaiting review
          </p>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/20 bg-red-500/10 p-4 flex items-center gap-3">
          <XCircle className="w-4 h-4 text-red-400 flex-shrink-0" />
          <p className="text-sm text-red-400">{error}</p>
          <button
            onClick={() => setError(null)}
            className="ml-auto text-red-400/50 hover:text-red-400"
          >
            Dismiss
          </button>
        </div>
      )}

      {messages.length === 0 ? (
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-12 text-center">
          <ClipboardCheck className="w-12 h-12 text-slate-600 mx-auto mb-4" />
          <p className="text-lg font-medium text-slate-300">All caught up!</p>
          <p className="text-sm text-slate-500 mt-1">No messages pending review</p>
          <button
            onClick={() => navigate('/outreach/new')}
            className="mt-4 px-4 py-2 text-sm bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 rounded-lg hover:bg-emerald-500/20 transition-colors"
          >
            Generate New Outreach
          </button>
        </div>
      ) : (
        <div className="space-y-4">
          {messages.map((msg) => (
            <div key={msg.id} className="space-y-2">
              <button
                onClick={() => navigate(`/prospects/${msg.prospect_id}`)}
                className="text-xs text-slate-500 hover:text-emerald-400 transition-colors"
              >
                View Prospect #{msg.prospect_id}
              </button>
              <MessageCard
                message={msg}
                showActions
                onApprove={handleApprove}
                onReject={handleReject}
                onEdit={handleEdit}
              />
            </div>
          ))}
        </div>
      )}

      {/* Edit Modal */}
      {editingMessage && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
          <div className="w-full max-w-2xl max-h-[85vh] overflow-y-auto rounded-2xl border border-slate-700 bg-slate-900 shadow-2xl">
            <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between">
              <h2 className="text-lg font-semibold text-slate-100">Edit Message</h2>
              <button
                onClick={() => setEditingMessage(null)}
                className="text-slate-500 hover:text-slate-300 transition-colors"
              >
                <XCircle className="w-5 h-5" />
              </button>
            </div>

            <div className="p-6 space-y-5">
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1.5">
                  LinkedIn DM
                </label>
                <textarea
                  value={editForm.linkedin_dm}
                  onChange={(e) =>
                    setEditForm((prev) => ({ ...prev, linkedin_dm: e.target.value }))
                  }
                  rows={6}
                  className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-sm text-slate-200 focus:outline-none focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/25 resize-none"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1.5">
                  Email Subject
                </label>
                <input
                  type="text"
                  value={editForm.cold_email_subject}
                  onChange={(e) =>
                    setEditForm((prev) => ({
                      ...prev,
                      cold_email_subject: e.target.value,
                    }))
                  }
                  className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-sm text-slate-200 focus:outline-none focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/25"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1.5">
                  Email Body
                </label>
                <textarea
                  value={editForm.cold_email_body}
                  onChange={(e) =>
                    setEditForm((prev) => ({
                      ...prev,
                      cold_email_body: e.target.value,
                    }))
                  }
                  rows={8}
                  className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-sm text-slate-200 focus:outline-none focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/25 resize-none"
                />
              </div>
            </div>

            <div className="px-6 py-4 border-t border-slate-800 flex items-center justify-end gap-3">
              <button
                onClick={() => setEditingMessage(null)}
                className="px-4 py-2 text-sm font-medium text-slate-400 hover:text-slate-200 transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleSaveEdit}
                disabled={saving}
                className="flex items-center gap-2 px-5 py-2 text-sm font-medium bg-emerald-500 hover:bg-emerald-600 disabled:bg-emerald-500/50 disabled:cursor-not-allowed text-white rounded-lg transition-colors"
              >
                {saving ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Saving...
                  </>
                ) : (
                  <>
                    <CheckCircle className="w-4 h-4" />
                    Save Changes
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
