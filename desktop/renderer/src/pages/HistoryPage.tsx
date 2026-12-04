import React, { useEffect, useState } from 'react';
import { Clock, CheckCircle2, XCircle, ChevronRight, Activity } from 'lucide-react';
import styles from './HistoryPage.module.css';

interface TaskStep {
  description: string;
  tool: string;
  timestamp: string;
}

interface Task {
  task_id: string;
  user_request: string;
  status: string;
  created_at: string;
  final_result: string | null;
  step_count: number;
  steps: TaskStep[];
}

export default function HistoryPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedTask, setSelectedTask] = useState<Task | null>(null);

  useEffect(() => {
    fetch('http://localhost:8787/tasks')
      .then(res => res.json())
      .then(data => {
        setTasks(data.tasks.reverse());
        setLoading(false);
      })
      .catch(err => {
        console.error(err);
        setLoading(false);
      });
  }, []);

  if (loading) return <div className={styles.loading}>Loading history...</div>;

  return (
    <div className={styles.page}>
      <div className={styles.sidebar}>
        <h2 className={styles.title}>Task History</h2>
        {tasks.length === 0 ? (
          <p className={styles.empty}>No tasks recorded yet.</p>
        ) : (
          <div className={styles.taskList}>
            {tasks.map(task => (
              <div 
                key={task.task_id} 
                className={`${styles.taskItem} ${selectedTask?.task_id === task.task_id ? styles.active : ''}`}
                onClick={() => setSelectedTask(task)}
              >
                <div className={styles.taskHeader}>
                  {task.status === 'completed' ? (
                    <CheckCircle2 size={16} className={styles.success} />
                  ) : task.status === 'failed' ? (
                    <XCircle size={16} className={styles.error} />
                  ) : (
                    <Activity size={16} className={styles.running} />
                  )}
                  <span className={styles.taskTime}>{new Date(task.created_at).toLocaleTimeString()}</span>
                </div>
                <p className={styles.taskRequest}>{task.user_request || "Voice command"}</p>
                <span className={styles.stepCount}>{task.step_count} steps</span>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className={styles.content}>
        {selectedTask ? (
          <div className={styles.timeline}>
            <h3 className={styles.timelineTitle}>Execution Timeline</h3>
            <div className={styles.timelineList}>
              {selectedTask.steps.map((step, idx) => (
                <div key={idx} className={styles.timelineStep}>
                  <div className={styles.timelineDot} />
                  <div className={styles.timelineContent}>
                    <div className={styles.timelineHeader}>
                      <span className={styles.timelineTool}>{step.tool || 'Agent'}</span>
                      <span className={styles.timelineTime}>{new Date(step.timestamp).toLocaleTimeString()}</span>
                    </div>
                    <p className={styles.timelineDesc}>{step.description}</p>
                  </div>
                </div>
              ))}
              {selectedTask.final_result && (
                <div className={`${styles.timelineStep} ${styles.finalStep}`}>
                  <div className={styles.timelineDotFinal} />
                  <div className={styles.timelineContent}>
                    <p className={styles.timelineFinalResult}>{selectedTask.final_result}</p>
                  </div>
                </div>
              )}
            </div>
          </div>
        ) : (
          <div className={styles.emptyContent}>
            <Clock size={48} className={styles.emptyIcon} />
            <p>Select a task to view its timeline</p>
          </div>
        )}
      </div>
    </div>
  );
}
