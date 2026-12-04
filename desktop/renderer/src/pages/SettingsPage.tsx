import React, { useState, useEffect } from 'react';
import { Settings, Cpu, Mic, Shield, Palette, CheckCircle2, XCircle } from 'lucide-react';
import { novaAPI } from '../lib/api';
import styles from './SettingsPage.module.css';

export default function SettingsPage() {
  const [health, setHealth] = useState<any>(null);

  useEffect(() => {
    novaAPI.health().then(setHealth).catch(() => setHealth({ status: 'error' }));
  }, []);

  return (
    <div className={styles.page}>
      <div className={styles.header}>
        <h1 className={styles.title}><Settings size={22} /> Settings</h1>
        <p className={styles.sub}>Configure Nova via your <code>.env</code> file and restart the backend.</p>
      </div>

      {/* Health status */}
      {health && (
        <div className={styles.section}>
          <h2 className={styles.sectionTitle}><Cpu size={16} /> System Health</h2>
          <div className={styles.healthGrid}>
            <HealthRow label="Backend" ok={health.status === 'ok'} />
            <HealthRow label="NVIDIA API Key" ok={health.nvidia_api_key_configured} />
            <HealthRow label="Dry Run Mode" ok={!health.dry_run} okLabel="OFF" badLabel="ON (no real actions)" />
          </div>
          <div className={styles.modelInfo}>
            <span className={styles.modelLabel}>Active Model</span>
            <code className={styles.modelValue}>{health.model ?? 'Unknown'}</code>
          </div>
        </div>
      )}

      {/* LLM Settings */}
      <div className={styles.section}>
        <h2 className={styles.sectionTitle}><Cpu size={16} /> AI / LLM</h2>
        <div className={styles.envTable}>
          <EnvRow k="NVIDIA_API_KEY" desc="Your NVIDIA NIM API key (required)" secret />
          <EnvRow k="NVIDIA_MODEL" desc="Model identifier" default="nvidia/nemotron-3-nano-omni-30b-a3b-reasoning" />
          <EnvRow k="NVIDIA_BASE_URL" desc="API base URL" default="https://integrate.api.nvidia.com/v1" />
        </div>
      </div>

      {/* Voice Settings */}
      <div className={styles.section}>
        <h2 className={styles.sectionTitle}><Mic size={16} /> Voice</h2>
        <div className={styles.envTable}>
          <EnvRow k="NOVA_WAKE_WORD" desc="Wake word/phrase" default="hey nova" />
          <EnvRow k="STT_PROVIDER" desc="Speech-to-text provider" default="whisper" />
          <EnvRow k="TTS_PROVIDER" desc="Text-to-speech provider" default="edge_tts" />
          <EnvRow k="NOVA_TTS_VOICE" desc="TTS voice name (edge-tts)" default="en-US-AriaNeural" />
        </div>
      </div>

      {/* Security Settings */}
      <div className={styles.section}>
        <h2 className={styles.sectionTitle}><Shield size={16} /> Security</h2>
        <div className={styles.envTable}>
          <EnvRow k="NOVA_REQUIRE_CONFIRMATION_ABOVE_RISK" desc="Ask for confirmation above this risk level" default="MEDIUM" />
          <EnvRow k="NOVA_DRY_RUN" desc="Dry run mode — log actions instead of executing them" default="false" />
          <EnvRow k="NOVA_LOG_LEVEL" desc="Log verbosity" default="INFO" />
        </div>
      </div>

      {/* Quick command guide */}
      <div className={styles.section}>
        <h2 className={styles.sectionTitle}><Palette size={16} /> Example Commands</h2>
        <div className={styles.examples}>
          {EXAMPLES.map(ex => (
            <div key={ex} className={styles.example}>
              <span className={styles.quote}>"</span>
              {ex}
              <span className={styles.quote}>"</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function HealthRow({ label, ok, okLabel = 'OK', badLabel = 'Not configured' }: { label: string; ok: boolean; okLabel?: string; badLabel?: string }) {
  return (
    <div className={styles.healthRow}>
      <span className={styles.healthLabel}>{label}</span>
      <span className={ok ? styles.ok : styles.bad}>
        {ok ? <CheckCircle2 size={13} /> : <XCircle size={13} />}
        {ok ? okLabel : badLabel}
      </span>
    </div>
  );
}

function EnvRow({ k, desc, default: def, secret }: { k: string; desc: string; default?: string; secret?: boolean }) {
  return (
    <div className={styles.envRow}>
      <code className={styles.envKey}>{k}</code>
      <span className={styles.envDesc}>{desc}</span>
      {def && <span className={styles.envDefault}>Default: {def}</span>}
      {secret && <span className={styles.envSecret}>● sensitive</span>}
    </div>
  );
}

const EXAMPLES = [
  'Open Chrome and search for n8n agent tutorials',
  'Open VS Code and start my hospital project',
  'Create a folder called AI Projects on my desktop',
  'Run ipconfig in PowerShell',
  'Move all PDFs from Downloads to Documents',
  'Take a screenshot and tell me what you see',
  'Remember that my hospital project is at D:\\Projects\\Hospital',
  'What do you remember about my projects?',
];
