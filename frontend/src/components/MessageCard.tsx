import ScoreBadge from './ScoreBadge';

export interface Message {
  id: number;
  prospect_id?: number;
  linkedin_dm: string;
  cold_email_subject: string;
  cold_email_body: string;
  project_used?: string;
  hook_used?: string;
  dm_score: number | null;
  email_score: number | null;
  status: string;
}

interface MessageCardProps {
  message: Message;
  onApprove?: (id: number) => void;
  onReject?: (id: number) => void;
  onEdit?: (message: Message) => void;
  showActions?: boolean;
  compact?: boolean;
}

export default function MessageCard({
  message,
  onApprove,
  onReject,
  onEdit,
  showActions = false,
  compact = false,
}: MessageCardProps) {
  const statusColors: Record<string, string> = {
    draft: 'bg-slate-500/20 text-slate-400 border-slate-500/30',
    approved: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
    rejected: 'bg-red-500/20 text-red-400 border-red-500/30',
    sent: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
  };

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/50 overflow-hidden">
      <div className="px-5 py-4 flex items-center justify-between border-b border-slate-800/50">
        <div className="flex items-center gap-3">
          <span
            className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${
              statusColors[message.status] || statusColors.draft
            }`}
          >
            {message.status}
          </span>
          {message.project_used && (
            <span className="text-xs text-slate-500">via {message.project_used}</span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <ScoreBadge score={message.dm_score} label="DM" />
          <ScoreBadge score={message.email_score} label="Email" />
        </div>
      </div>

      <div className="p-5 space-y-4">
        {message.linkedin_dm && (
          <div>
            <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
              LinkedIn DM
            </h4>
            <p className={`text-sm text-slate-300 whitespace-pre-wrap ${compact ? 'line-clamp-3' : ''}`}>
              {message.linkedin_dm}
            </p>
          </div>
        )}

        {message.cold_email_subject && (
          <div>
            <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
              Cold Email
            </h4>
            <p className="text-sm font-medium text-slate-200 mb-1">
              Subject: {message.cold_email_subject}
            </p>
            <p className={`text-sm text-slate-300 whitespace-pre-wrap ${compact ? 'line-clamp-3' : ''}`}>
              {message.cold_email_body}
            </p>
          </div>
        )}

        {message.hook_used && (
          <div>
            <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wider mb-2">
              Hook Used
            </h4>
            <p className="text-sm text-slate-400 italic">{message.hook_used}</p>
          </div>
        )}
      </div>

      {showActions && (
        <div className="px-5 py-3 border-t border-slate-800/50 flex items-center gap-2 justify-end bg-slate-900/30">
          {onEdit && (
            <button
              onClick={() => onEdit(message)}
              className="px-3 py-1.5 text-xs font-medium rounded-lg bg-slate-800 text-slate-300 hover:bg-slate-700 transition-colors"
            >
              Edit
            </button>
          )}
          {onReject && (
            <button
              onClick={() => onReject(message.id)}
              className="px-3 py-1.5 text-xs font-medium rounded-lg bg-red-500/10 text-red-400 border border-red-500/20 hover:bg-red-500/20 transition-colors"
            >
              Reject
            </button>
          )}
          {onApprove && (
            <button
              onClick={() => onApprove(message.id)}
              className="px-3 py-1.5 text-xs font-medium rounded-lg bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 hover:bg-emerald-500/20 transition-colors"
            >
              Approve
            </button>
          )}
        </div>
      )}
    </div>
  );
}
