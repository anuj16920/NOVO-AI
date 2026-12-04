import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  Home, Zap, CheckSquare, Clock, Database, Settings, Cpu, Mic, Activity, ListTodo, HardDrive, Wrench, Settings2
} from 'lucide-react';
import { useNova } from '../context/NovaContext';
import styles from './Sidebar.module.css';

const NAV = [
  { to: '/',        icon: Home,        label: 'Home' },
  { to: '/agent',   icon: Zap,         label: 'Live Agent' },
  { to: '/tasks',   icon: CheckSquare, label: 'Tasks' },
  { to: '/history', icon: Clock,       label: 'History' },
  { to: '/memory',  icon: Database,    label: 'Memory' },
  { to: '/tools',   icon: Wrench,      label: 'Tools' },
  { to: '/diagnostics', icon: Settings2, label: 'Diagnostics' },
  { to: '/settings',icon: Settings,    label: 'Settings' },
];

export default function Sidebar() {
  const { state } = useNova();
  return (
    <aside className={styles.sidebar}>
      <div className={styles.logo}>
        <div className={styles.logoIcon}>
          <Cpu size={18} strokeWidth={1.5} />
        </div>
      </div>

      <nav className={styles.nav}>
        {NAV.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              `${styles.link} ${isActive ? styles.active : ''}`
            }
          >
            <Icon size={18} strokeWidth={1.5} />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      {/* Agent state indicator at bottom */}
      <div className={styles.footer}>
        <div className={`${styles.stateChip} ${styles[state.agentState]}`}>
          <div className={styles.stateDot} />
          <span>{state.agentState.toUpperCase()}</span>
        </div>
      </div>
    </aside>
  );
}
