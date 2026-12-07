import React from 'react';
import {
  Folder,
  Layers,
  Code2,
  TestTube,
  PlaySquare,
  GitBranch,
} from 'lucide-react';
import { ProjectInfo } from '../../types/development';

interface ProjectAnalysisCardProps {
  project: ProjectInfo;
  onDiagnose?: () => void;
  isLoading?: boolean;
}

export const ProjectAnalysisCard: React.FC<ProjectAnalysisCardProps> = ({
  project,
  onDiagnose,
  isLoading = false,
}) => {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-4 shadow-lg space-y-4">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-indigo-400">
            <Folder className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h3 className="font-bold text-slate-100 text-sm">{project.project_name}</h3>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-indigo-500/20 text-indigo-300 border border-indigo-500/30 uppercase">
                {project.project_type}
              </span>
            </div>
            <p className="text-xs text-slate-400 font-mono truncate max-w-sm">
              {project.project_path}
            </p>
          </div>
        </div>

        {onDiagnose && (
          <button
            onClick={onDiagnose}
            disabled={isLoading}
            className="px-3 py-1.5 rounded-xl text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white transition active:scale-95 disabled:opacity-50 shadow-md"
          >
            {isLoading ? 'Diagnosticando...' : '🔍 Diagnosticar'}
          </button>
        )}
      </div>

      {/* Frameworks & Languages */}
      <div className="grid grid-cols-2 gap-2 text-xs">
        <div className="bg-slate-950/60 p-2.5 rounded-xl border border-slate-800/80 space-y-1">
          <div className="flex items-center gap-1.5 text-slate-400 font-medium text-[11px]">
            <Layers className="w-3.5 h-3.5 text-sky-400" />
            <span>Frameworks</span>
          </div>
          <div className="flex flex-wrap gap-1">
            {project.frameworks.length > 0 ? (
              project.frameworks.map((f, i) => (
                <span
                  key={i}
                  className="px-2 py-0.5 rounded-md text-[11px] bg-sky-500/10 text-sky-300 border border-sky-500/20 font-medium"
                >
                  {f}
                </span>
              ))
            ) : (
              <span className="text-slate-500 italic">No detectados</span>
            )}
          </div>
        </div>

        <div className="bg-slate-950/60 p-2.5 rounded-xl border border-slate-800/80 space-y-1">
          <div className="flex items-center gap-1.5 text-slate-400 font-medium text-[11px]">
            <Code2 className="w-3.5 h-3.5 text-emerald-400" />
            <span>Lenguajes</span>
          </div>
          <div className="flex flex-wrap gap-1">
            {project.languages.map((l, i) => (
              <span
                key={i}
                className="px-2 py-0.5 rounded-md text-[11px] bg-emerald-500/10 text-emerald-300 border border-emerald-500/20 font-medium"
              >
                {l}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Tests, Scripts & Git */}
      <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-800 text-[11px] text-slate-400">
        <div className="flex items-center gap-1.5">
          <TestTube className="w-3.5 h-3.5 text-amber-400" />
          <span>Pruebas:</span>
          <span className="font-semibold text-slate-200">
            {project.test_frameworks.join(', ') || 'N/D'} ({project.total_test_files} archivos)
          </span>
        </div>

        <div className="flex items-center gap-1.5">
          <PlaySquare className="w-3.5 h-3.5 text-purple-400" />
          <span>Scripts:</span>
          <span className="font-mono text-purple-300">
            {project.available_scripts.slice(0, 3).join(', ') || 'Ninguno'}
          </span>
        </div>

        <div className="flex items-center gap-1">
          <GitBranch className="w-3.5 h-3.5 text-rose-400" />
          <span>Git:</span>
          <span className={project.has_git ? 'text-emerald-400 font-bold' : 'text-slate-500'}>
            {project.has_git ? 'Activo' : 'No'}
          </span>
        </div>
      </div>
    </div>
  );
};
