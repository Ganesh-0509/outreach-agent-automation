import { useState, useEffect, useCallback } from 'react';
import { BookOpen, Search, Copy, Check, FileText, Code2, Hash, Folder } from 'lucide-react';
import FileTree from '../components/FileTree';

interface TreeNode {
  name: string;
  path: string;
  type: 'file' | 'directory';
  size?: number;
  extension?: string;
  children?: TreeNode[];
}

interface FileContent {
  path: string;
  name: string;
  content: string;
  lines: number;
  size: number;
  language: string;
  description: string;
}

// Descriptions for directories
const DIR_DESCRIPTIONS: Record<string, string> = {
  'src/agents': 'AI agents — 4 specialized agents that form the outreach pipeline: Research, Mapper, Writer, Verifier',
  'src/api': 'FastAPI REST API — backend server with endpoints for prospects, messages, outreach, and file browsing',
  'src/cli/commands': 'CLI commands — Typer-based commands: run, batch, review, history, config, portfolio',
  'src/db': 'Database layer — SQLite with 6 tables and repository pattern for CRUD operations',
  'src/graph': 'Workflow orchestration — pipeline that chains agents: research → map → write → verify → review',
  'src/llm': 'LLM abstraction — client supporting Anthropic, Groq, Bytez, Ollama with retry and cost tracking',
  'src/models': 'Pydantic models — data structures for prospects, messages, research results, campaigns',
  'src/utils': 'Utilities — config loader, web search (Tavily+DDG), text processing, message validators',
  'data/prompts': 'Jinja2 prompts — 8 templates that instruct the LLM how to research, map, write, and verify',
  'tests': 'Test suite — 17 tests covering models, text utilities, and message validators',
};

export default function Library() {
  const [tree, setTree] = useState<TreeNode[]>([]);
  const [selectedPath, setSelectedPath] = useState<string | null>(null);
  const [fileContent, setFileContent] = useState<FileContent | null>(null);
  const [expandedDirs, setExpandedDirs] = useState<Set<string>>(new Set());
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [fileLoading, setFileLoading] = useState(false);
  const [copied, setCopied] = useState(false);

  // Load file tree
  useEffect(() => {
    fetch('/api/library/tree')
      .then((r) => r.json())
      .then((data) => {
        setTree(data.tree);
        // Auto-expand first level
        const firstLevel = new Set<string>();
        data.tree.forEach((node: TreeNode) => {
          if (node.type === 'directory') firstLevel.add(node.path);
        });
        setExpandedDirs(firstLevel);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  // Load file content
  const loadFile = useCallback((path: string) => {
    setSelectedPath(path);
    setFileLoading(true);
    setCopied(false);
    fetch(`/api/library/file?path=${encodeURIComponent(path)}`)
      .then((r) => r.json())
      .then((data) => {
        setFileContent(data);
        setFileLoading(false);
      })
      .catch(() => setFileLoading(false));
  }, []);

  // Toggle directory
  const toggleDir = useCallback((path: string) => {
    setExpandedDirs((prev) => {
      const next = new Set(prev);
      if (next.has(path)) next.delete(path);
      else next.add(path);
      return next;
    });
  }, []);

  // Copy content
  const handleCopy = useCallback(() => {
    if (fileContent) {
      navigator.clipboard.writeText(fileContent.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  }, [fileContent]);

  // Filter tree by search
  const filterTree = useCallback(
    (nodes: TreeNode[]): TreeNode[] => {
      if (!search) return nodes;
      const q = search.toLowerCase();
      return nodes
        .map((node) => {
          if (node.type === 'directory') {
            const children = filterTree(node.children || []);
            if (children.length > 0 || node.name.toLowerCase().includes(q)) {
              return { ...node, children };
            }
            return null;
          }
          if (node.name.toLowerCase().includes(q)) return node;
          return null;
        })
        .filter(Boolean) as TreeNode[];
    },
    [search]
  );

  const filteredTree = filterTree(tree);

  // Get directory description
  const getDirDescription = (path: string): string => {
    return DIR_DESCRIPTIONS[path] || '';
  };

  return (
    <div className="h-[calc(100vh-5rem)] flex gap-0 -mt-6 -mx-6">
      {/* Sidebar — File Tree */}
      <div className="w-80 flex-shrink-0 bg-slate-900 border-r border-slate-800 flex flex-col">
        {/* Header */}
        <div className="p-4 border-b border-slate-800">
          <div className="flex items-center gap-2 mb-3">
            <BookOpen className="w-5 h-5 text-emerald-400" />
            <h2 className="text-sm font-semibold text-slate-100">Project Library</h2>
          </div>
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-500" />
            <input
              type="text"
              placeholder="Search files..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full bg-slate-800 border border-slate-700 rounded-lg pl-9 pr-3 py-2 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-emerald-500/50 focus:ring-1 focus:ring-emerald-500/20"
            />
          </div>
        </div>

        {/* Tree */}
        <div className="flex-1 overflow-y-auto p-2">
          {loading ? (
            <div className="flex items-center justify-center h-32">
              <div className="animate-spin w-5 h-5 border-2 border-emerald-400 border-t-transparent rounded-full" />
            </div>
          ) : (
            <FileTree
              tree={filteredTree}
              selectedPath={selectedPath}
              onSelect={loadFile}
              expandedDirs={expandedDirs}
              onToggleDir={toggleDir}
            />
          )}
        </div>

        {/* Stats */}
        <div className="p-3 border-t border-slate-800">
          <p className="text-xs text-slate-500">
            {countFiles(tree)} files across {countDirs(tree)} modules
          </p>
        </div>
      </div>

      {/* Main — File Viewer */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {selectedPath && fileContent ? (
          <>
            {/* File Header */}
            <div className="bg-slate-900/50 border-b border-slate-800 px-6 py-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <Code2 className="w-5 h-5 text-emerald-400" />
                  <div>
                    <h3 className="text-sm font-medium text-slate-100">{selectedPath}</h3>
                    {fileContent.description && (
                      <p className="text-xs text-slate-400 mt-0.5">{fileContent.description}</p>
                    )}
                  </div>
                </div>
                <div className="flex items-center gap-4">
                  <div className="flex items-center gap-3 text-xs text-slate-500">
                    <span className="flex items-center gap-1">
                      <Hash className="w-3 h-3" />
                      {fileContent.lines} lines
                    </span>
                    <span>{formatSize(fileContent.size)}</span>
                    <span className="bg-slate-800 px-2 py-0.5 rounded text-slate-400">
                      {fileContent.language}
                    </span>
                  </div>
                  <button
                    onClick={handleCopy}
                    className="flex items-center gap-1.5 px-3 py-1.5 text-xs bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-md transition-colors"
                  >
                    {copied ? (
                      <>
                        <Check className="w-3.5 h-3.5 text-emerald-400" />
                        Copied
                      </>
                    ) : (
                      <>
                        <Copy className="w-3.5 h-3.5" />
                        Copy
                      </>
                    )}
                  </button>
                </div>
              </div>
            </div>

            {/* File Content */}
            <div className="flex-1 overflow-auto bg-slate-950">
              {fileLoading ? (
                <div className="flex items-center justify-center h-full">
                  <div className="animate-spin w-6 h-6 border-2 border-emerald-400 border-t-transparent rounded-full" />
                </div>
              ) : (
                <div className="font-mono text-sm leading-relaxed">
                  {fileContent.content.split('\n').map((line, i) => (
                    <div
                      key={i}
                      className="flex hover:bg-slate-800/30 transition-colors"
                    >
                      <span className="w-12 flex-shrink-0 text-right pr-4 text-slate-600 select-none border-r border-slate-800/50 bg-slate-900/30">
                        {i + 1}
                      </span>
                      <pre className="flex-1 px-4 py-0.5 overflow-x-auto">
                        <code className="text-slate-300">{line || ' '}</code>
                      </pre>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </>
        ) : selectedPath && tree.find((n) => n.type === 'directory' && n.path === selectedPath) ? (
          /* Directory selected — show description */
          <div className="flex-1 flex items-center justify-center">
            <div className="text-center max-w-md">
              <Folder className="w-16 h-16 text-slate-700 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-slate-300 mb-2">
                {selectedPath.split('/').pop()}
              </h3>
              <p className="text-sm text-slate-500">
                {getDirDescription(selectedPath) || 'Select a file to view its contents'}
              </p>
            </div>
          </div>
        ) : (
          /* Nothing selected */
          <div className="flex-1 flex items-center justify-center">
            <div className="text-center">
              <FileText className="w-16 h-16 text-slate-800 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-slate-500 mb-2">
                Select a file to explore
              </h3>
              <p className="text-sm text-slate-600 max-w-md">
                Browse the project structure on the left. Each file has a description
                explaining what it does and how it fits into the outreach pipeline.
              </p>

              {/* Quick stats */}
              <div className="mt-8 grid grid-cols-3 gap-4 max-w-sm mx-auto">
                <QuickStat label="Agents" count="4" color="purple" />
                <QuickStat label="Prompts" count="8" color="amber" />
                <QuickStat label="Tests" count="17" color="emerald" />
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function QuickStat({ label, count, color }: { label: string; count: string; color: string }) {
  const colorMap: Record<string, string> = {
    purple: 'bg-purple-500/10 text-purple-400 border-purple-500/20',
    amber: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
    emerald: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
    blue: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
  };
  return (
    <div className={`rounded-lg border p-3 ${colorMap[color]}`}>
      <div className="text-2xl font-bold">{count}</div>
      <div className="text-xs opacity-70">{label}</div>
    </div>
  );
}

function countFiles(nodes: TreeNode[]): number {
  return nodes.reduce((acc, node) => {
    if (node.type === 'file') return acc + 1;
    return acc + countFiles(node.children || []);
  }, 0);
}

function countDirs(nodes: TreeNode[]): number {
  return nodes.reduce((acc, node) => {
    if (node.type === 'directory') return acc + 1 + countDirs(node.children || []);
    return acc;
  }, 0);
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes}B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)}KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)}MB`;
}
