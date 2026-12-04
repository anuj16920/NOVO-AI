import React, { createContext, useContext, useEffect, useReducer, useCallback } from 'react';
import { novaAPI, NovaEvent } from '../lib/api';

// ── State ──────────────────────────────────────────────────────────────────
export type VoiceState = 'idle' | 'listening' | 'processing' | 'speaking' | 'error';
export type AgentState = 'idle' | 'planning' | 'running' | 'waiting' | 'completed' | 'error';

export interface TaskStep {
  description: string;
  tool: string | null;
  timestamp: number;
}

export interface Task {
  task_id: string;
  user_request: string;
  status: string;
  created_at: number;
  updated_at: number;
  final_result: string | null;
  step_count: number;
  steps: TaskStep[];
}

export interface ConfirmationRequest {
  tool: string;
  arguments: Record<string, any>;
  risk: string;
  reason: string;
}

export interface NovaState {
  connected: boolean;
  voiceState: VoiceState;
  voiceText: string | null;
  voiceVolume: number;
  agentState: AgentState;
  currentCommand: string | null;
  currentResult: string | null;
  activityLog: Array<{ id: number; text: string; type: string; time: string }>;
  tasks: Task[];
  pendingConfirmation: ConfirmationRequest | null;
  healthOk: boolean;
}

type Action =
  | { type: 'WS_CONNECTED' }
  | { type: 'WS_DISCONNECTED' }
  | { type: 'VOICE_STATE'; state: VoiceState; text: string | null }
  | { type: 'VOICE_VOLUME'; volume: number }
  | { type: 'COMMAND_RECEIVED'; text: string }
  | { type: 'COMMAND_COMPLETE'; result: string }
  | { type: 'STOPPED' }
  | { type: 'CONFIRMATION_REQUIRED'; payload: ConfirmationRequest }
  | { type: 'CONFIRMATION_RESOLVED' }
  | { type: 'LOG'; entry: { text: string; type: string } }
  | { type: 'TASKS_LOADED'; tasks: Task[] }
  | { type: 'HEALTH_OK'; ok: boolean };

let logId = 0;
const ts = () => new Date().toLocaleTimeString('en', { hour12: false });

function reducer(state: NovaState, action: Action): NovaState {
  switch (action.type) {
    case 'WS_CONNECTED':
      return { ...state, connected: true };
    case 'WS_DISCONNECTED':
      return { ...state, connected: false };
    case 'VOICE_STATE':
      return { ...state, voiceState: action.state, voiceText: action.text ?? state.voiceText };
    case 'VOICE_VOLUME':
      return { ...state, voiceVolume: action.volume };
    case 'COMMAND_RECEIVED':
      return {
        ...state,
        currentCommand: action.text,
        currentResult: null,
        agentState: 'planning',
        activityLog: [
          { id: ++logId, text: `Command: "${action.text}"`, type: 'command', time: ts() },
          ...state.activityLog,
        ].slice(0, 100),
      };
    case 'COMMAND_COMPLETE':
      return {
        ...state,
        currentResult: action.result,
        agentState: 'completed',
        activityLog: [
          { id: ++logId, text: action.result, type: 'result', time: ts() },
          ...state.activityLog,
        ].slice(0, 100),
      };
    case 'STOPPED':
      return { ...state, agentState: 'idle' };
    case 'CONFIRMATION_REQUIRED':
      return {
        ...state,
        pendingConfirmation: action.payload,
        agentState: 'waiting',
        activityLog: [
          { id: ++logId, text: `⚠ Confirmation needed: ${action.payload.tool} (${action.payload.risk})`, type: 'warn', time: ts() },
          ...state.activityLog,
        ].slice(0, 100),
      };
    case 'CONFIRMATION_RESOLVED':
      return { ...state, pendingConfirmation: null, agentState: 'running' };
    case 'LOG':
      return {
        ...state,
        activityLog: [
          { id: ++logId, text: action.entry.text, type: action.entry.type, time: ts() },
          ...state.activityLog,
        ].slice(0, 100),
      };
    case 'TASKS_LOADED':
      return { ...state, tasks: action.tasks };
    case 'HEALTH_OK':
      return { ...state, healthOk: action.ok };
    default:
      return state;
  }
}

const initialState: NovaState = {
  connected: false,
  voiceState: 'idle',
  voiceText: null,
  voiceVolume: 0,
  agentState: 'idle',
  currentCommand: null,
  currentResult: null,
  activityLog: [],
  tasks: [],
  pendingConfirmation: null,
  healthOk: false,
};

// ── Context ────────────────────────────────────────────────────────────────
interface NovaContextType {
  state: NovaState;
  dispatch: React.Dispatch<Action>;
  sendCommand: (text: string) => Promise<void>;
  stop: () => Promise<void>;
  confirm: (approved: boolean) => Promise<void>;
  startVoice: () => Promise<void>;
  stopVoice: () => Promise<void>;
  pushToTalk: () => Promise<void>;
  refreshTasks: () => Promise<void>;
}

const NovaContext = createContext<NovaContextType | null>(null);

export function NovaProvider({ children }: { children: React.ReactNode }) {
  const [state, dispatch] = useReducer(reducer, initialState);

  useEffect(() => {
    // Connect WebSocket
    novaAPI.connect();

    const unsubs = [
      novaAPI.on('ws_connected', () => {
        dispatch({ type: 'WS_CONNECTED' });
        dispatch({ type: 'LOG', entry: { text: 'Connected to Nova backend.', type: 'system' } });
      }),
      novaAPI.on('ws_disconnected', () => {
        dispatch({ type: 'WS_DISCONNECTED' });
        dispatch({ type: 'LOG', entry: { text: 'Disconnected from backend. Reconnecting…', type: 'error' } });
      }),
      novaAPI.on('voice_state', (e) => dispatch({ type: 'VOICE_STATE', state: e.state, text: e.text })),
      novaAPI.on('voice_volume', (e) => dispatch({ type: 'VOICE_VOLUME', volume: e.volume })),
      novaAPI.on('command_received', (e) => dispatch({ type: 'COMMAND_RECEIVED', text: e.text })),
      novaAPI.on('command_complete', (e) => dispatch({ type: 'COMMAND_COMPLETE', result: e.result })),
      novaAPI.on('stopped', () => dispatch({ type: 'STOPPED' })),
      novaAPI.on('confirmation_required', (e) => dispatch({
        type: 'CONFIRMATION_REQUIRED',
        payload: { tool: e.tool, arguments: e.arguments, risk: e.risk, reason: e.reason },
      })),
    ];

    // Check health
    novaAPI.health().then(h => dispatch({ type: 'HEALTH_OK', ok: h.status === 'ok' })).catch(() => {});

    return () => {
      unsubs.forEach(u => u());
      novaAPI.disconnect();
    };
  }, []);

  const sendCommand = useCallback(async (text: string) => {
    dispatch({ type: 'COMMAND_RECEIVED', text });
    const result = await novaAPI.sendCommand(text);
    dispatch({ type: 'COMMAND_COMPLETE', result });
  }, []);

  const stop = useCallback(async () => {
    await novaAPI.stop();
    dispatch({ type: 'STOPPED' });
  }, []);

  const confirm = useCallback(async (approved: boolean) => {
    await novaAPI.confirmAction(approved);
    dispatch({ type: 'CONFIRMATION_RESOLVED' });
  }, []);

  const startVoice = useCallback(async () => {
    await novaAPI.startVoice(true);
  }, []);

  const stopVoice = useCallback(async () => {
    await novaAPI.stopVoice();
  }, []);

  const pushToTalk = useCallback(async () => {
    await novaAPI.pushToTalk();
  }, []);

  const refreshTasks = useCallback(async () => {
    const data = await novaAPI.getTasks();
    dispatch({ type: 'TASKS_LOADED', tasks: data.tasks ?? [] });
  }, []);

  return (
    <NovaContext.Provider value={{ state, dispatch, sendCommand, stop, confirm, startVoice, stopVoice, pushToTalk, refreshTasks }}>
      {children}
    </NovaContext.Provider>
  );
}

export function useNova() {
  const ctx = useContext(NovaContext);
  if (!ctx) throw new Error('useNova must be used inside NovaProvider');
  return ctx;
}
