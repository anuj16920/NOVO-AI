import React, { useEffect, useState } from 'react';
import { Activity, Server, Cpu, HardDrive, Brain, Eye, Mic, Volume2 } from 'lucide-react';
import styles from './DiagnosticsPage.module.css';

interface HealthData {
  agent: { status: string; provider: string; model: string };
  vision: { status: string; provider: string; model: string };
  stt: { status: string; provider: string };
  tts: { status: string; provider: string };
  memory: { status: string; db_path: string };
  cpu_usage: number;
  ram_usage: number;
}

export default function DiagnosticsPage() {
  const [data, setData] = useState<HealthData | null>(null);

  useEffect(() => {
    const fetchHealth = () => {
      fetch('http://localhost:8787/health/detailed')
        .then(res => res.json())
        .then(setData)
        .catch(console.error);
    };
    
    fetchHealth();
    const interval = setInterval(fetchHealth, 5000);
    return () => clearInterval(interval);
  }, []);

  if (!data) return <div className={styles.loading}>Loading system diagnostics...</div>;

  return (
    <div className={styles.page}>
      <h2 className={styles.title}>System Diagnostics</h2>
      
      <div className={styles.grid}>
        {/* Hardware */}
        <div className={styles.card}>
          <div className={styles.cardHeader}>
            <Cpu size={20} className={styles.icon} />
            <h3>System Resources</h3>
          </div>
          <div className={styles.stat}>
            <span>CPU Usage:</span>
            <strong>{data.cpu_usage}%</strong>
          </div>
          <div className={styles.stat}>
            <span>RAM Usage:</span>
            <strong>{data.ram_usage}%</strong>
          </div>
        </div>

        {/* AI Brain */}
        <div className={styles.card}>
          <div className={styles.cardHeader}>
            <Brain size={20} className={styles.icon} />
            <h3>Agent Core</h3>
          </div>
          <div className={styles.stat}>
            <span>Status:</span>
            <strong className={styles[data.agent.status]}>{data.agent.status}</strong>
          </div>
          <div className={styles.stat}>
            <span>Provider:</span>
            <strong>{data.agent.provider}</strong>
          </div>
          <div className={styles.stat}>
            <span>Model:</span>
            <strong>{data.agent.model}</strong>
          </div>
        </div>

        {/* Vision */}
        <div className={styles.card}>
          <div className={styles.cardHeader}>
            <Eye size={20} className={styles.icon} />
            <h3>Vision Perception</h3>
          </div>
          <div className={styles.stat}>
            <span>Status:</span>
            <strong className={styles[data.vision.status]}>{data.vision.status}</strong>
          </div>
          <div className={styles.stat}>
            <span>Model:</span>
            <strong>{data.vision.model}</strong>
          </div>
        </div>

        {/* STT */}
        <div className={styles.card}>
          <div className={styles.cardHeader}>
            <Mic size={20} className={styles.icon} />
            <h3>Speech to Text (STT)</h3>
          </div>
          <div className={styles.stat}>
            <span>Status:</span>
            <strong className={styles[data.stt.status]}>{data.stt.status}</strong>
          </div>
          <div className={styles.stat}>
            <span>Provider:</span>
            <strong>{data.stt.provider}</strong>
          </div>
        </div>

        {/* TTS */}
        <div className={styles.card}>
          <div className={styles.cardHeader}>
            <Volume2 size={20} className={styles.icon} />
            <h3>Text to Speech (TTS)</h3>
          </div>
          <div className={styles.stat}>
            <span>Status:</span>
            <strong className={styles[data.tts.status]}>{data.tts.status}</strong>
          </div>
          <div className={styles.stat}>
            <span>Provider:</span>
            <strong>{data.tts.provider}</strong>
          </div>
        </div>

        {/* Memory */}
        <div className={styles.card}>
          <div className={styles.cardHeader}>
            <HardDrive size={20} className={styles.icon} />
            <h3>Memory Storage</h3>
          </div>
          <div className={styles.stat}>
            <span>Status:</span>
            <strong className={styles[data.memory.status]}>{data.memory.status}</strong>
          </div>
          <div className={styles.stat}>
            <span>Path:</span>
            <strong className={styles.path}>{data.memory.db_path}</strong>
          </div>
        </div>
      </div>
    </div>
  );
}
