import React, { useEffect } from 'react';
import { CheckSquare, CheckCircle2, XCircle, Clock, Loader2, AlertTriangle } from 'lucide-react';
import { useNova } from '../context/NovaContext';
import styles from './TasksPage.module.css';

const STATUS_MAP: Record<string, { icon: React.ReactNode; color: string; label: string }> = {
  planning:    { icon: <Loader2 size={12} className={styles.spin} />, color: 'cyan',   label: 'Planning' },
  running:     { icon: <Loader2 size={12} className={styles.spin} />, color: 'accent', label: 'Running' },
  waiting:     { icon: <AlertTriangle size={12} />,                    color: 'yellow', label: 'Waiting' },
  completed:   { icon: <CheckCircle2 size={12} />,                     color: 'green',  label: 'Completed' },
  failed:      { icon: <XCircle size={12} />,                          color: 'red',    label: 'Failed' },
  cancelled:   { icon: <XCircle size={12} />,                          color: 'muted',  label: 'Cancelled' },
};

export default function TasksPage() {
  const { state, refreshTasks } = useNova();

  useEffect(() => {
    refreshTasks();
  }, []);

  return (
    <div className={styles.page}>
      <div className={styles.header}>
        <h1 className={styles.title}><CheckSquare size={22} /> Tasks</h1>
        <button className={styles.refreshBtn} onClick={refreshTasks}>Refresh</button>
      </div>

      <div className={styles.list}>
        {state.tasks.length === 0 ? (
          <div className={styles.empty}>
            <CheckSquare size={32} strokeWidth={1} />
            <p>No tasks yet.</p>
          </div>
        ) : (
          state.tasks.map(task => {
            const statusInfo = STATUS_MAP[task.status] ?? { icon: null, color: 'muted', label: task.status };
            return (
              <div key={task.task_id} className={styles.card}>
                <div className={styles.cardHeader}>
                  <div className={`${styles.statusBadge} nova-badge badge-${statusInfo.color}`}>
                    {statusInfo.icon}
                    {statusInfo.label}
                  </div>
                  <span className={styles.cardTime}>
                    {new Date(task.created_at * 1000).toLocaleString('en', { timeStyle: 'short', dateStyle: 'short' })}
                  </span>
                </div>
                <p className={styles.cardCmd}>"{task.user_request}"</p>
                {task.final_result && (
                  <p className={styles.cardResult}>{task.final_result}</p>
                )}
                <div className={styles.cardFooter}>
                  <span className={styles.cardMeta}>
                    <Clock size={11} /> {task.step_count} steps
                  </span>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
