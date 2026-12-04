import React from 'react';
import { Routes, Route } from 'react-router-dom';
import { NovaProvider } from './context/NovaContext';
import Sidebar from './components/Sidebar';
import TitleBar from './components/TitleBar';
import ConfirmationModal from './components/ConfirmationModal';
import HomePage from './pages/HomePage';
import LiveAgentPage from './pages/LiveAgentPage';
import TasksPage from './pages/TasksPage';
import HistoryPage from './pages/HistoryPage';
import MemoryPage from './pages/MemoryPage';
import ToolsPage from './pages/ToolsPage';
import DiagnosticsPage from './pages/DiagnosticsPage';
import SettingsPage from './pages/SettingsPage';
import { useNova } from './context/NovaContext';
import styles from './styles/App.module.css';

function AppShell() {
  const { state } = useNova();
  return (
    <div className={styles.shell}>
      <TitleBar />
      <div className={styles.body}>
        <Sidebar />
        <main className={styles.main}>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/agent" element={<LiveAgentPage />} />
            <Route path="/tasks" element={<TasksPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/memory" element={<MemoryPage />} />
            <Route path="/tools" element={<ToolsPage />} />
            <Route path="/diagnostics" element={<DiagnosticsPage />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Routes>
        </main>
      </div>
      {state.pendingConfirmation && <ConfirmationModal />}
    </div>
  );
}

export default function App() {
  return (
    <NovaProvider>
      <AppShell />
    </NovaProvider>
  );
}
