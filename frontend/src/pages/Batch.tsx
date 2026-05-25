import { useState, useRef, useEffect } from 'react';
import { Upload, Loader2, CheckCircle, AlertCircle, FileSpreadsheet } from 'lucide-react';

interface BatchProgress {
  current: number;
  total: number;
  company: string;
  status: string;
}

interface BatchResult {
  company: string;
  status: string;
  prospect_id?: number;
  error?: string;
}

export default function Batch() {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [batchId, setBatchId] = useState<string | null>(null);
  const [progress, setProgress] = useState<BatchProgress | null>(null);
  const [results, setResults] = useState<BatchResult[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [complete, setComplete] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  function connectWebSocket(bId: string) {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const ws = new WebSocket(`${protocol}//${window.location.host}/ws/batch/${bId}`);
    wsRef.current = ws;

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);

      if (data.type === 'progress') {
        setProgress({
          current: data.current,
          total: data.total,
          company: data.company,
          status: data.status,
        });
        setResults((prev) => [
          ...prev,
          { company: data.company, status: data.status },
        ]);
      } else if (data.type === 'complete') {
        setComplete(true);
        setUploading(false);
        if (data.results) {
          setResults(data.results);
        }
        ws.close();
      }
    };

    ws.onerror = () => {
      setError('WebSocket connection error');
      setUploading(false);
    };

    ws.onclose = () => {
      if (!complete) {
        // Poll for final status if WS closes prematurely
      }
    };
  }

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    setError(null);
    setProgress(null);
    setResults([]);
    setComplete(false);
    setBatchId(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await fetch('/api/outreach/batch', {
        method: 'POST',
        body: formData,
      });

      if (!res.ok) {
        const data = await res.json().catch(() => null);
        throw new Error(data?.detail || 'Upload failed');
      }

      const { batch_id, total } = await res.json();
      setBatchId(batch_id);
      setProgress({ current: 0, total, company: '', status: 'starting' });
      connectWebSocket(batch_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
      setUploading(false);
    }

    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  }

  const progressPercent = progress
    ? Math.round((progress.current / progress.total) * 100)
    : 0;

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Batch Outreach</h1>
        <p className="text-slate-400 mt-1">
          Upload a CSV file to run outreach on multiple prospects
        </p>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-8">
        <div
          className={`border-2 border-dashed rounded-xl p-10 text-center transition-colors ${
            uploading
              ? 'border-emerald-500/30 bg-emerald-500/5'
              : 'border-slate-700 hover:border-slate-600 hover:bg-slate-800/30'
          }`}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv"
            onChange={handleUpload}
            className="hidden"
            id="csv-upload"
            disabled={uploading}
          />
          <label htmlFor="csv-upload" className="cursor-pointer">
            {uploading ? (
              <Loader2 className="w-10 h-10 text-emerald-400 mx-auto mb-4 animate-spin" />
            ) : (
              <Upload className="w-10 h-10 text-slate-500 mx-auto mb-4" />
            )}
            <p className="text-sm font-medium text-slate-300">
              {uploading ? 'Processing...' : 'Click to upload CSV'}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              CSV with columns: company_name, company_url, contact_name, contact_role, notes
            </p>
          </label>
        </div>
      </div>

      {progress && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-300">Progress</h3>
            <span className="text-sm text-slate-400">
              {progress.current} / {progress.total}
            </span>
          </div>

          <div className="w-full bg-slate-800 rounded-full h-2.5">
            <div
              className="bg-emerald-500 h-2.5 rounded-full transition-all duration-500"
              style={{ width: `${progressPercent}%` }}
            />
          </div>

          <div className="flex items-center justify-between text-sm">
            <span className="text-slate-500">
              {progress.company && `Processing: ${progress.company}`}
            </span>
            <span className="text-emerald-400 font-medium">{progressPercent}%</span>
          </div>

          {batchId && (
            <p className="text-xs text-slate-600 font-mono">Batch ID: {batchId}</p>
          )}
        </div>
      )}

      {results.length > 0 && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 overflow-hidden">
          <div className="px-5 py-3.5 border-b border-slate-800/50 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-300">Results</h3>
            <span className="text-xs text-slate-500">{results.length} processed</span>
          </div>
          <div className="max-h-72 overflow-y-auto divide-y divide-slate-800/30">
            {results.map((r, i) => (
              <div key={i} className="px-5 py-3 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <FileSpreadsheet className="w-4 h-4 text-slate-500" />
                  <span className="text-sm text-slate-300">{r.company}</span>
                </div>
                <div className="flex items-center gap-2">
                  {r.status === 'success' || r.status === 'completed' ? (
                    <span className="flex items-center gap-1 text-xs text-emerald-400">
                      <CheckCircle className="w-3.5 h-3.5" />
                      Success
                    </span>
                  ) : r.status === 'error' || r.status === 'failed' ? (
                    <span className="flex items-center gap-1 text-xs text-red-400">
                      <AlertCircle className="w-3.5 h-3.5" />
                      {r.error || 'Failed'}
                    </span>
                  ) : (
                    <span className="text-xs text-slate-500">{r.status}</span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {complete && (
        <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/10 p-5 flex items-center gap-3">
          <CheckCircle className="w-5 h-5 text-emerald-400 flex-shrink-0" />
          <div>
            <p className="text-sm font-medium text-emerald-400">Batch processing complete!</p>
            <p className="text-xs text-emerald-400/70 mt-0.5">
              {results.filter((r) => r.status === 'success' || r.status === 'completed').length} of{' '}
              {results.length} succeeded
            </p>
          </div>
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
