import React from 'react';
import { AlertTriangle, X, Check } from 'lucide-react';
import { useNova } from '../context/NovaContext';
import styles from './ConfirmationModal.module.css';

export default function ConfirmationModal() {
  const { state, confirm } = useNova();
  const req = state.pendingConfirmation;
  if (!req) return null;

  const riskClass = req.risk?.toLowerCase() ?? 'medium';

  return (
    <div className={styles.overlay}>
      <div className={styles.modal}>
        <div className={styles.header}>
          <div className={`${styles.riskBadge} nova-badge badge-${riskClass}`}>
            <AlertTriangle size={12} />
            {req.risk} RISK
          </div>
          <h2 className={styles.title}>Security Check</h2>
        </div>

        <div className={styles.body}>
          <div className={styles.actionRow}>
            <span className={styles.label}>Action</span>
            <code className={styles.value}>{req.tool}</code>
          </div>
          <div className={styles.actionRow}>
            <span className={styles.label}>Reason</span>
            <span className={styles.value}>{req.reason}</span>
          </div>
          {Object.keys(req.arguments ?? {}).length > 0 && (
            <div className={styles.args}>
              <span className={styles.label}>Arguments</span>
              <pre className={styles.code}>
                {JSON.stringify(req.arguments, null, 2)}
              </pre>
            </div>
          )}
        </div>

        <div className={styles.footer}>
          <button className={styles.cancelBtn} onClick={() => confirm(false)}>
            <X size={14} /> Cancel
          </button>
          <button className={styles.confirmBtn} onClick={() => confirm(true)}>
            <Check size={14} /> Confirm
          </button>
        </div>
      </div>
    </div>
  );
}
