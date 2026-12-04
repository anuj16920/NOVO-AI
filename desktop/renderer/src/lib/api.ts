/**
 * Nova API client — handles REST + WebSocket communication with the backend.
 */

const BASE_URL = 'http://127.0.0.1:8787';

export interface NovaEvent {
  type: string;
  [key: string]: any;
}

export type EventHandler = (event: NovaEvent) => void;

class NovaAPI {
  private ws: WebSocket | null = null;
  private handlers: Map<string, EventHandler[]> = new Map();
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private reconnectDelay = 2000;

  // ── WebSocket ────────────────────────────────────────────────────────────
  connect() {
    if (this.ws?.readyState === WebSocket.OPEN) return;

    this.ws = new WebSocket('ws://127.0.0.1:8787/ws');

    this.ws.onopen = () => {
      this.reconnectDelay = 2000;
      this.emit({ type: 'ws_connected' });
    };

    this.ws.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data) as NovaEvent;
        this.emit(data);
      } catch {}
    };

    this.ws.onclose = () => {
      this.emit({ type: 'ws_disconnected' });
      this.reconnectTimer = setTimeout(() => this.connect(), this.reconnectDelay);
      this.reconnectDelay = Math.min(this.reconnectDelay * 1.5, 30000);
    };

    this.ws.onerror = () => {
      this.ws?.close();
    };
  }

  disconnect() {
    if (this.reconnectTimer) clearTimeout(this.reconnectTimer);
    this.ws?.close();
    this.ws = null;
  }

  on(type: string, handler: EventHandler) {
    if (!this.handlers.has(type)) this.handlers.set(type, []);
    this.handlers.get(type)!.push(handler);
    return () => this.off(type, handler);
  }

  off(type: string, handler: EventHandler) {
    const arr = this.handlers.get(type);
    if (arr) {
      const idx = arr.indexOf(handler);
      if (idx !== -1) arr.splice(idx, 1);
    }
  }

  private emit(event: NovaEvent) {
    const arr = this.handlers.get(event.type) ?? [];
    const all = this.handlers.get('*') ?? [];
    [...arr, ...all].forEach(h => h(event));
  }

  sendWS(data: object) {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data));
    }
  }

  // ── REST ─────────────────────────────────────────────────────────────────
  async sendCommand(text: string): Promise<string> {
    const res = await fetch(`${BASE_URL}/command`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    });
    const data = await res.json();
    return data.result ?? 'No response.';
  }

  async stop(): Promise<void> {
    await fetch(`${BASE_URL}/stop`, { method: 'POST' });
  }

  async health() {
    const res = await fetch(`${BASE_URL}/health`);
    return res.json();
  }

  async getTasks() {
    const res = await fetch(`${BASE_URL}/tasks`);
    return res.json();
  }

  async getMemory() {
    const res = await fetch(`${BASE_URL}/memory`);
    return res.json();
  }

  async forgetMemory(category: string, key: string) {
    await fetch(`${BASE_URL}/memory/${encodeURIComponent(category)}/${encodeURIComponent(key)}`, {
      method: 'DELETE',
    });
  }

  async confirmAction(approved: boolean) {
    await fetch(`${BASE_URL}/confirm/${approved}`, { method: 'POST' });
  }

  async startVoice(wakeWord = true) {
    const res = await fetch(`${BASE_URL}/voice/start?wake_word=${wakeWord}`, { method: 'POST' });
    return res.json();
  }

  async stopVoice() {
    await fetch(`${BASE_URL}/voice/stop`, { method: 'POST' });
  }

  async pushToTalk() {
    const res = await fetch(`${BASE_URL}/voice/listen`, { method: 'POST' });
    return res.json();
  }
}

export const novaAPI = new NovaAPI();
