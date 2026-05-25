import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Send, Loader2, CheckCircle, AlertCircle } from 'lucide-react';

interface OutreachForm {
  company_name: string;
  company_url: string;
  contact_name: string;
  contact_role: string;
  notes: string;
}

interface JobStatus {
  job_id: string;
  status: string;
  current_stage: string | null;
  error: string | null;
  prospect_id: number | null;
  message_id: number | null;
}

export default function NewOutreach() {
  const navigate = useNavigate();
  const [form, setForm] = useState<OutreachForm>({
    company_name: '',
    company_url: '',
    contact_name: '',
    contact_role: '',
    notes: '',
  });
  const [submitting, setSubmitting] = useState(false);
  const [jobStatus, setJobStatus] = useState<JobStatus | null>(null);
  const [error, setError] = useState<string | null>(null);

  function updateForm(field: keyof OutreachForm, value: string) {
    setForm((prev) => ({ ...prev, [field]: value }));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setJobStatus(null);

    try {
      const res = await fetch('/api/outreach/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      });

      if (!res.ok) {
        const data = await res.json().catch(() => null);
        throw new Error(data?.detail || 'Failed to start outreach');
      }

      const { job_id } = await res.json();
      pollStatus(job_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'An error occurred');
      setSubmitting(false);
    }
  }

  async function pollStatus(jobId: string) {
    const maxAttempts = 60;
    for (let i = 0; i < maxAttempts; i++) {
      try {
        const res = await fetch(`/api/outreach/status/${jobId}`);
        if (!res.ok) throw new Error('Failed to fetch status');

        const status: JobStatus = await res.json();
        setJobStatus(status);

        if (status.status === 'completed') {
          setSubmitting(false);
          return;
        }
        if (status.status === 'failed') {
          setError(status.error || 'Outreach job failed');
          setSubmitting(false);
          return;
        }
      } catch {
        // continue polling
      }

      await new Promise((r) => setTimeout(r, 2000));
    }

    setError('Job timed out');
    setSubmitting(false);
  }

  const stageLabels: Record<string, string> = {
    researching: 'Researching company...',
    generating: 'Generating messages...',
    scoring: 'Scoring output...',
    saving: 'Saving results...',
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">New Outreach</h1>
        <p className="text-slate-400 mt-1">
          Generate personalized outreach messages for a prospect
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5">
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-6 space-y-5">
          <div>
            <label className="block text-sm font-medium text-slate-300 mb-1.5">
              Company Name <span className="text-red-400">*</span>
            </label>
            <input
              type="text"
              required
              value={form.company_name}
              onChange={(e) => updateForm('company_name', e.target.value)}
              placeholder="Acme Corp"
              className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/25"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-300 mb-1.5">
              Company URL <span className="text-red-400">*</span>
            </label>
            <input
              type="url"
              required
              value={form.company_url}
              onChange={(e) => updateForm('company_url', e.target.value)}
              placeholder="https://acme.com"
              className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/25"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-1.5">
                Contact Name <span className="text-red-400">*</span>
              </label>
              <input
                type="text"
                required
                value={form.contact_name}
                onChange={(e) => updateForm('contact_name', e.target.value)}
                placeholder="Jane Doe"
                className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/25"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-1.5">
                Contact Role
              </label>
              <input
                type="text"
                value={form.contact_role}
                onChange={(e) => updateForm('contact_role', e.target.value)}
                placeholder="CTO"
                className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/25"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-300 mb-1.5">
              Notes
            </label>
            <textarea
              value={form.notes}
              onChange={(e) => updateForm('notes', e.target.value)}
              placeholder="Any additional context about this prospect..."
              rows={3}
              className="w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-lg text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/25 resize-none"
            />
          </div>
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="w-full flex items-center justify-center gap-2 px-6 py-3 bg-emerald-500 hover:bg-emerald-600 disabled:bg-emerald-500/50 disabled:cursor-not-allowed text-white font-medium rounded-lg transition-colors"
        >
          {submitting ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Generating...
            </>
          ) : (
            <>
              <Send className="w-4 h-4" />
              Generate Outreach
            </>
          )}
        </button>
      </form>

      {jobStatus && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-5">
          <h3 className="text-sm font-semibold text-slate-300 mb-3">Job Status</h3>
          <div className="space-y-2">
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-500">Job ID</span>
              <span className="text-slate-300 font-mono text-xs">{jobStatus.job_id}</span>
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-500">Status</span>
              <span className="text-slate-300">{jobStatus.status}</span>
            </div>
            {jobStatus.current_stage && (
              <div className="flex items-center justify-between text-sm">
                <span className="text-slate-500">Stage</span>
                <span className="text-emerald-400">
                  {stageLabels[jobStatus.current_stage] || jobStatus.current_stage}
                </span>
              </div>
            )}
          </div>
        </div>
      )}

      {jobStatus?.status === 'completed' && jobStatus.prospect_id && (
        <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <CheckCircle className="w-5 h-5 text-emerald-400" />
            <div>
              <p className="text-sm font-medium text-emerald-400">Outreach generated successfully!</p>
              <p className="text-xs text-emerald-400/70 mt-0.5">
                Messages created and ready for review
              </p>
            </div>
          </div>
          <button
            onClick={() => navigate(`/prospects/${jobStatus.prospect_id}`)}
            className="px-4 py-2 text-sm bg-emerald-500/20 text-emerald-300 rounded-lg hover:bg-emerald-500/30 transition-colors"
          >
            View Prospect
          </button>
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-red-500/20 bg-red-500/10 p-5 flex items-center gap-3">
          <AlertCircle className="w-5 h-5 text-red-400 flex-shrink-0" />
          <div>
            <p className="text-sm font-medium text-red-400">Error</p>
            <p className="text-xs text-red-400/70 mt-0.5">{error}</p>
          </div>
        </div>
      )}
    </div>
  );
}
