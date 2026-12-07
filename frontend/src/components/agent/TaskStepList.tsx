import React from 'react';
import { AgentTaskStep } from '../../types/agent';
import { TaskStepCard } from './TaskStepCard';

interface TaskStepListProps {
  steps: AgentTaskStep[];
}

export const TaskStepList: React.FC<TaskStepListProps> = ({ steps }) => {
  if (!steps || steps.length === 0) {
    return (
      <div className="p-4 text-center text-xs text-slate-500">
        No hay pasos definidos en el plan actual.
      </div>
    );
  }

  // Identificar el paso activo
  const activeStep = steps.find((s) =>
    ['WAITING_APPROVAL', 'WAITING_FOR_USER', 'APPROVED', 'EXECUTING', 'VERIFYING'].includes(s.state)
  );

  return (
    <div className="space-y-2.5">
      {steps.map((step) => (
        <TaskStepCard
          key={step.id}
          step={step}
          isCurrent={activeStep?.id === step.id}
        />
      ))}
    </div>
  );
};
