import React from 'react';
import { Minus, Maximize2, X } from 'lucide-react';
import { useNova } from '../context/NovaContext';
import styles from './TitleBar.module.css';

export default function TitleBar() {
  const { state } = useNova();

  const minimize = () => (window as any).electronAPI?.minimize();
  const maximize = () => (window as any).electronAPI?.maximize();
  const close = () => (window as any).electronAPI?.close();

  return (
    <div className={styles.bar}>
      {/* Drag region */}
      <div className={styles.drag}>
        <div className={styles.logo}>
          <div className={`${styles.dot} ${state.connected ? styles.connected : styles.disconnected}`} />
          <span className={styles.brand}>NOVA</span>
          <span className={styles.sub}>AI Agent</span>
        </div>
      </div>

      <div className={styles.status}>
        {state.connected ? (
          <span className={styles.online}>● Backend Online</span>
        ) : (
          <span className={styles.offline}>● Reconnecting…</span>
        )}
      </div>

      {/* Window controls */}
      <div className={styles.controls}>
        <button onClick={minimize} className={styles.btn} title="Minimize">
          <Minus size={12} />
        </button>
        <button onClick={maximize} className={styles.btn} title="Maximize">
          <Maximize2 size={12} />
        </button>
        <button onClick={close} className={`${styles.btn} ${styles.closeBtn}`} title="Close">
          <X size={12} />
        </button>
      </div>
    </div>
  );
}
