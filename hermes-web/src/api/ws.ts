import { useEffect } from 'react';

type EventCallback = (data: unknown) => void;

export class DashboardWS {
  private ws: WebSocket | null = null;
  private listeners: Map<string, Set<EventCallback>> = new Map();
  private retryDelay = 1000;
  private maxRetry = 30000;
  private url = '';
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;

  get connected(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN;
  }

  get connecting(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.CONNECTING;
  }

  connect(url: string): void {
    this.url = url;
    this.cleanup();
    this.ws = new WebSocket(url);

    this.ws.onopen = () => {
      this.retryDelay = 1000;
      this.emit('_status', { connected: true });
    };

    this.ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        if (msg.type) {
          this.emit(msg.type, msg);
        }
      } catch {
        // ignore non-JSON
      }
    };

    this.ws.onclose = () => {
      this.emit('_status', { connected: false });
      this.scheduleReconnect();
    };

    this.ws.onerror = () => {
      this.ws?.close();
    };
  }

  disconnect(): void {
    this.cleanup();
    this.ws = null;
  }

  on(type: string, cb: EventCallback): void {
    if (!this.listeners.has(type)) {
      this.listeners.set(type, new Set());
    }
    this.listeners.get(type)!.add(cb);
  }

  off(type: string, cb: EventCallback): void {
    this.listeners.get(type)?.delete(cb);
  }

  private emit(type: string, data: unknown): void {
    this.listeners.get(type)?.forEach((cb) => cb(data));
  }

  private scheduleReconnect(): void {
    if (this.reconnectTimer) clearTimeout(this.reconnectTimer);
    this.reconnectTimer = setTimeout(() => {
      this.retryDelay = Math.min(this.retryDelay * 2, this.maxRetry);
      this.connect(this.url);
    }, this.retryDelay);
  }

  private cleanup(): void {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.ws) {
      this.ws.onopen = null;
      this.ws.onmessage = null;
      this.ws.onclose = null;
      this.ws.onerror = null;
      if (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING) {
        this.ws.close();
      }
    }
  }
}

export const dashboardWS = new DashboardWS();

export function useWebSocket(type: string, callback: (data: unknown) => void): void {
  useEffect(() => {
    dashboardWS.on(type, callback);
    return () => { dashboardWS.off(type, callback); };
  }, [type, callback]);
}
