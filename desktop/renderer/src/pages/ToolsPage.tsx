import React, { useEffect, useState } from 'react';
import { Wrench, ShieldAlert } from 'lucide-react';
import styles from './ToolsPage.module.css';

interface Tool {
  name: string;
  description: string;
  risk_level: string;
}

export default function ToolsPage() {
  const [tools, setTools] = useState<Tool[]>([]);
  const [loading, setLoading] = useState(true);

  // Since we don't have a direct /tools endpoint yet, we can either mock it or just show a static list of tool categories
  // For the sake of the page existing per spec 9, we'll list the categories that are available in the backend.
  const categories = [
    { name: 'Windows Tools', description: 'Open, close, focus, and manage Windows applications.', risk: 'SAFE' },
    { name: 'Terminal Tools', description: 'Execute CLI commands and read output.', risk: 'HIGH' },
    { name: 'File Tools', description: 'Read, write, search, move, and delete files.', risk: 'MEDIUM' },
    { name: 'Browser Tools', description: 'Navigate, search, and extract web data via Playwright.', risk: 'SAFE' },
    { name: 'Keyboard Tools', description: 'Type text and execute keyboard shortcuts.', risk: 'LOW' },
    { name: 'Mouse Tools', description: 'Move and click the mouse pointer.', risk: 'LOW' },
    { name: 'Screen Tools', description: 'Capture screen and analyze visual elements.', risk: 'SAFE' },
    { name: 'Process Tools', description: 'List and terminate running processes.', risk: 'HIGH' },
    { name: 'System Tools', description: 'Get CPU, RAM, and OS diagnostics.', risk: 'SAFE' },
    { name: 'Verification Tools', description: 'Check if files, ports, and windows exist.', risk: 'SAFE' },
    { name: 'Memory Tools', description: 'Remember and recall semantic information.', risk: 'SAFE' },
  ];

  return (
    <div className={styles.page}>
      <div className={styles.header}>
        <Wrench size={24} className={styles.icon} />
        <h2 className={styles.title}>Registered Tools</h2>
      </div>
      <p className={styles.subtitle}>These are the capabilities available to the AgentCore.</p>

      <div className={styles.grid}>
        {categories.map(cat => (
          <div key={cat.name} className={styles.card}>
            <div className={styles.cardHeader}>
              <h3 className={styles.cardTitle}>{cat.name}</h3>
              <span className={`${styles.riskBadge} ${styles[cat.risk.toLowerCase()]}`}>
                {cat.risk === 'HIGH' && <ShieldAlert size={14} />}
                {cat.risk}
              </span>
            </div>
            <p className={styles.cardDesc}>{cat.description}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
