import React, { useEffect } from 'react';
import { Zap, Clock, Cpu, ChevronRight, CheckCircle2, XCircle, Loader2, AlertTriangle } from 'lucide-react';
import { useNova } from '../context/NovaContext';
import styles from './LiveAgentPage.module.css';

const STATUS_ICON: Record<string, React.ReactNode> = {
  planning:    <Loader2 size={14} className={styles.spin} />,
  running:     <Zap size={14} />,
  waiting:     <AlertTriangle size={14} />,
  completed:   <CheckCircle2 size={14} />,
  failed:      <XCircle size={14} />,
  cancelled:   <XCircle size={14} />,
};

const STATUS_COLOR: Record<string, string> = {
  planning:  'cyan',
  running:   'accent',
  waiting:   'yellow',
  completed: 'green',
  failed:    'red',
  cancelled: 'muted',
};

export default function LiveAgentPage() {
  const { state, refreshTasks } = useNova();

  useEffect(() => {
    refreshTasks();
    const id = setInterval(refreshTasks, 3000);
    return () => clearInterval(id);
  }, [refreshTasks]);

  const currentTask = state.tasks.find(t =>
    ['planning', 'running', 'waiting'].includes(t.status)
  );

  return (
    <div className={styles.page}>
      <div className={styles.header}>
        <h1 className={styles.title}>
          <Zap size={22} />
          Live Agent
        </h1>
        <p className={styles.subtitle}>Real-time agent execution trace</p>
      </div>

      {/* Current task overview */}
      <div className={styles.statusBar}>
        <div className={styles.agentState}>
          <div className={`${styles.stateDot} ${styles[state.agentState]}`} />
          <span className={styles.stateLabel}>{state.agentState.toUpperCase()}</span>
        </div>
        {state.currentCommand && (
          <div className={styles.currentCmd}>
            <ChevronRight size={12} />
            <span>"{state.currentCommand}"</span>
          </div>
        )}
      </div>

      {/* Active task trace */}
      {currentTask ? (
        <div className={styles.taskTrace}>
          <div className={styles.taskHeader}>
            <Cpu size={14} />
            <span className={styles.taskGoal}>{currentTask.user_request}</span>
            <span className={`nova-badge badge-${STATUS_COLOR[currentTask.status] ?? 'low'}`}>
              {STATUS_ICON[currentTask.status]}
              {currentTask.status}
            </span>
          </div>

          <div className={styles.steps}>
            {currentTask.steps.map((step, i) => (
              <div key={i} className={styles.step}>
                <div className={styles.stepLine}>
                  <div className={styles.stepDot} />
                  {i < currentTask.steps.length - 1 && <div className={styles.stepConnector} />}
                </div>
                <div className={styles.stepContent}>
                  <span className={styles.stepDesc}>{step.description}</span>
                  {step.tool && (
                    <code className={styles.stepTool}>{step.tool}</code>
                  )}
                  <span className={styles.stepTime}>
                    {new Date(step.timestamp * 1000).toLocaleTimeString('en', { hour12: false })}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : (
        <div className={styles.empty}>
          <div className={styles.emptyIcon}>
            <Zap size={32} strokeWidth={1} />
          </div>
          <p>No active task. Send a command from the Home page.</p>
        </div>
      )}

      {/* Recent tasks sidebar */}
      <div className={styles.recentSection}>
        <h3 className={styles.sectionTitle}>
          <Clock size={14} />
          Recent
        </h3>
        <div className={styles.recentList}>
          {state.tasks.slice(0, 10).map(task => (
            <div key={task.task_id} className={styles.recentItem}>
              <div className={`${styles.recentDot} ${styles[`dot_${task.status}`]}`} />
              <div className={styles.recentContent}>
                <span className={styles.recentCmd}>{task.user_request}</span>
                <span className={styles.recentMeta}>
                  {task.status} · {task.step_count} steps
                </span>
              </div>
            </div>
          ))}
          {state.tasks.length === 0 && (
            <p className={styles.emptySmall}>No tasks yet.</p>
          )}
        </div>
      </div>
    </div>
  );
}
