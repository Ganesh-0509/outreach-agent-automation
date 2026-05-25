import { useState } from 'react';
import {
  ChevronRight,
  ChevronDown,
  File,
  Folder,
  FolderOpen,
  FileCode,
  FileJson,
  FileText,
  Settings,
  Database,
  TestTube,
  Puzzle,
} from 'lucide-react';

interface TreeNode {
  name: string;
  path: string;
  type: 'file' | 'directory';
  size?: number;
  extension?: string;
  children?: TreeNode[];
}

interface FileTreeProps {
  tree: TreeNode[];
  selectedPath: string | null;
  onSelect: (path: string) => void;
  expandedDirs: Set<string>;
  onToggleDir: (path: string) => void;
}

function getFileIcon(node: TreeNode) {
  if (node.type === 'directory') return null;

  const ext = node.extension || '';
  const name = node.name;

  if (name === 'config.yaml' || name === '.env.example') return <Settings className="w-4 h-4 text-amber-400" />;
  if (ext === '.py') return <FileCode className="w-4 h-4 text-blue-400" />;
  if (ext === '.ts' || ext === '.tsx') return <FileCode className="w-4 h-4 text-cyan-400" />;
  if (ext === '.json') return <FileJson className="w-4 h-4 text-yellow-400" />;
  if (ext === '.jinja2') return <Puzzle className="w-4 h-4 text-purple-400" />;
  if (ext === '.toml') return <Settings className="w-4 h-4 text-orange-400" />;
  if (ext === '.csv') return <Database className="w-4 h-4 text-green-400" />;
  if (ext === '.md') return <FileText className="w-4 h-4 text-slate-400" />;
  if (name.startsWith('test_')) return <TestTube className="w-4 h-4 text-emerald-400" />;

  return <File className="w-4 h-4 text-slate-400" />;
}

function getDirIcon(name: string) {
  if (name === 'agents') return <Puzzle className="w-4 h-4 text-purple-400" />;
  if (name === 'api') return <FileCode className="w-4 h-4 text-emerald-400" />;
  if (name === 'prompts') return <FileText className="w-4 h-4 text-amber-400" />;
  if (name === 'db') return <Database className="w-4 h-4 text-blue-400" />;
  if (name === 'tests') return <TestTube className="w-4 h-4 text-green-400" />;
  if (name === 'models') return <FileJson className="w-4 h-4 text-cyan-400" />;
  return <Folder className="w-4 h-4 text-slate-400" />;
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes}B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)}KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)}MB`;
}

function TreeNodeComponent({
  node,
  depth,
  selectedPath,
  onSelect,
  expandedDirs,
  onToggleDir,
}: {
  node: TreeNode;
  depth: number;
  selectedPath: string | null;
  onSelect: (path: string) => void;
  expandedDirs: Set<string>;
  onToggleDir: (path: string) => void;
}) {
  const isDir = node.type === 'directory';
  const isExpanded = expandedDirs.has(node.path);
  const isSelected = selectedPath === node.path;

  return (
    <div>
      <button
        onClick={() => {
          if (isDir) {
            onToggleDir(node.path);
          } else {
            onSelect(node.path);
          }
        }}
        className={`w-full flex items-center gap-1.5 py-1 px-2 rounded-md text-sm transition-colors group ${
          isSelected
            ? 'bg-emerald-500/15 text-emerald-400'
            : 'text-slate-300 hover:bg-slate-800/60 hover:text-slate-100'
        }`}
        style={{ paddingLeft: `${depth * 16 + 8}px` }}
      >
        {isDir ? (
          <>
            {isExpanded ? (
              <ChevronDown className="w-3.5 h-3.5 text-slate-500 flex-shrink-0" />
            ) : (
              <ChevronRight className="w-3.5 h-3.5 text-slate-500 flex-shrink-0" />
            )}
            {isExpanded ? (
              <FolderOpen className="w-4 h-4 text-amber-400 flex-shrink-0" />
            ) : (
              getDirIcon(node.name)
            )}
          </>
        ) : (
          <>
            <span className="w-3.5 flex-shrink-0" />
            {getFileIcon(node)}
          </>
        )}
        <span className="truncate flex-1 text-left">{node.name}</span>
        {!isDir && node.size !== undefined && (
          <span className="text-xs text-slate-600 group-hover:text-slate-500 flex-shrink-0">
            {formatSize(node.size)}
          </span>
        )}
      </button>

      {isDir && isExpanded && node.children && (
        <div>
          {node.children.map((child) => (
            <TreeNodeComponent
              key={child.path}
              node={child}
              depth={depth + 1}
              selectedPath={selectedPath}
              onSelect={onSelect}
              expandedDirs={expandedDirs}
              onToggleDir={onToggleDir}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export default function FileTree({
  tree,
  selectedPath,
  onSelect,
  expandedDirs,
  onToggleDir,
}: FileTreeProps) {
  return (
    <div className="py-1">
      {tree.map((node) => (
        <TreeNodeComponent
          key={node.path}
          node={node}
          depth={0}
          selectedPath={selectedPath}
          onSelect={onSelect}
          expandedDirs={expandedDirs}
          onToggleDir={onToggleDir}
        />
      ))}
    </div>
  );
}
