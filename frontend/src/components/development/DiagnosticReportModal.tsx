import React from 'react';
import {
  X,
  AlertOctagon,
  CheckCircle,
  AlertTriangle,
  FileCode,
  ShieldAlert,
} from 'lucide-react';
import { useDevAssistantStore } from '../../stores/useDevAssistantStore';
import { ProjectAnalysisCard } from './ProjectAnalysisCard';

export const DiagnosticReportModal: React.FC = () => {
  const {
    activeProject,
    activeDiagnostic,
    isDevModalOpen,
    isLoading,
    setIsDevModalOpen,
    diagnoseProject,
  } = useDevAssistantStore();

  if (!isDevModalOpen) return null;

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bg-slate-900 border border-slate-700/80 rounded-2xl max-w-3xl w-full max-h-[85vh] flex flex-col shadow-2xl overflow-hidden animate-fade-in">
        {/* Modal Header */}
        <div className="px-6 py-4 bg-slate-950/80 border-b border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-indigo-400">
              <AlertOctagon className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-100">
                Diagnóstico y Asistente de Desarrollo (Fase 12)
              </h2>
              <p className="text-xs text-slate-400">
                Análisis estático, suites de pruebas y detección estructurada de errores
              </p>
            </div>
          </div>

          <button
            onClick={() => setIsDevModalOpen(false)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="flex-1 p-6 overflow-y-auto space-y-5">
          {/* Project Summary Card */}
          {activeProject && (
            <ProjectAnalysisCard
              project={activeProject}
              onDiagnose={() => diagnoseProject(activeProject.project_path, true, false)}
              isLoading={isLoading}
            />
          )}

          {/* Diagnostic Status Summary */}
          {activeDiagnostic && (
            <div className="space-y-4">
              <div className="grid grid-cols-3 gap-3 text-xs">
                <div
                  className={`p-3 rounded-xl border flex items-center gap-2.5 ${
                    activeDiagnostic.total_errors === 0
                      ? 'bg-emerald-950/20 border-emerald-500/30 text-emerald-300'
                      : 'bg-rose-950/20 border-rose-500/30 text-rose-300'
                  }`}
                >
                  {activeDiagnostic.total_errors === 0 ? (
                    <CheckCircle className="w-5 h-5 text-emerald-400 flex-shrink-0" />
                  ) : (
                    <AlertOctagon className="w-5 h-5 text-rose-400 flex-shrink-0" />
                  )}
                  <div>
                    <div className="text-[11px] text-slate-400 font-medium">Errores Detectados</div>
                    <div className="text-sm font-bold">{activeDiagnostic.total_errors}</div>
                  </div>
                </div>

                <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center gap-2.5">
                  <CheckCircle className="w-5 h-5 text-emerald-400 flex-shrink-0" />
                  <div>
                    <div className="text-[11px] text-slate-400 font-medium">Pruebas Superadas</div>
                    <div className="text-sm font-bold text-slate-200">{activeDiagnostic.passed_tests}</div>
                  </div>
                </div>

                <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 flex items-center gap-2.5">
                  <AlertTriangle className="w-5 h-5 text-amber-400 flex-shrink-0" />
                  <div>
                    <div className="text-[11px] text-slate-400 font-medium">Pruebas Fallidas</div>
                    <div className="text-sm font-bold text-slate-200">{activeDiagnostic.failed_tests}</div>
                  </div>
                </div>
              </div>

              {/* Errors List */}
              <div className="space-y-2">
                <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider">
                  Detalles de Errores ({activeDiagnostic.errors.length})
                </h4>

                {activeDiagnostic.errors.length === 0 ? (
                  <div className="p-4 bg-emerald-950/10 border border-emerald-500/20 rounded-xl text-center text-xs text-emerald-300">
                    ✓ No se detectaron fallos en las pruebas ni errores de compilación.
                  </div>
                ) : (
                  activeDiagnostic.errors.map((err, idx) => (
                    <div
                      key={idx}
                      className="p-3.5 bg-slate-950 border border-slate-800/90 rounded-xl space-y-1.5"
                    >
                      <div className="flex items-center justify-between text-xs">
                        <div className="flex items-center gap-1.5 text-slate-200 font-medium">
                          <FileCode className="w-3.5 h-3.5 text-indigo-400" />
                          <span className="font-mono text-indigo-300">{err.file_path}</span>
                          {err.line_number && (
                            <span className="text-slate-500 font-mono">: {err.line_number}</span>
                          )}
                        </div>
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-500/10 text-rose-300 border border-rose-500/30">
                          {err.error_type}
                        </span>
                      </div>
                      <p className="text-xs text-rose-300/90 font-mono whitespace-pre-wrap bg-rose-950/20 p-2 rounded-lg border border-rose-900/30">
                        {err.message}
                      </p>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>

        {/* Modal Footer */}
        <div className="px-6 py-3 bg-slate-950/80 border-t border-slate-800 flex items-center justify-between text-xs text-slate-400">
          <div className="flex items-center gap-1.5">
            <ShieldAlert className="w-4 h-4 text-emerald-400" />
            <span>Datos del proyecto procesados como texto no confiable (Fase 12)</span>
          </div>

          <button
            onClick={() => setIsDevModalOpen(false)}
            className="px-4 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 transition font-medium"
          >
            Cerrar
          </button>
        </div>
      </div>
    </div>
  );
};
