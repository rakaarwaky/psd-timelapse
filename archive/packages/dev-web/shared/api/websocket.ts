/**
 * Tujuan: Menyediakan klien WebSocket untuk komunikasi real-time.
 * Masalah: Aplikasi membutuhkan update instan untuk progres render, log sistem, dan event penting lainnya.
 * Solusi: Kelas WebSocketClient dengan dukungan auto-reconnect, pengiriman pesan berbasis tipe, dan sistem handler event fleksibel.
 *
 * WebSocket Client
 * ================
 * Real-time communication with backend for job progress, logs, and events.
 */

type MessageHandler = (data: unknown) => void;
type ConnectionHandler = () => void;
type ErrorHandler = (error: Event) => void;

interface WebSocketOptions {
  url?: string;
  reconnect?: boolean;
  reconnectInterval?: number;
  maxReconnectAttempts?: number;
}

class WebSocketClient {
  private ws: WebSocket | null = null;
  private handlers: Map<string, Set<MessageHandler>> = new Map();
  private onConnect: ConnectionHandler | null = null;
  private onDisconnect: ConnectionHandler | null = null;
  private onError: ErrorHandler | null = null;
  private reconnectAttempts = 0;
  private options: Required<WebSocketOptions>;

  constructor(options: WebSocketOptions = {}) {
    this.options = {
      url: import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws',
      reconnect: true,
      reconnectInterval: 3000,
      maxReconnectAttempts: 5,
      ...options,
    };
  }

  connect(): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        this.ws = new WebSocket(this.options.url);

        this.ws.onopen = () => {
          console.log('[WebSocket] Connected');
          this.reconnectAttempts = 0;
          this.onConnect?.();
          resolve();
        };

        this.ws.onclose = () => {
          console.log('[WebSocket] Disconnected');
          this.onDisconnect?.();
          this.attemptReconnect();
        };

        this.ws.onerror = (error) => {
          console.error('[WebSocket] Error:', error);
          this.onError?.(error);
          reject(error);
        };

        this.ws.onmessage = (event) => {
          try {
            const message = JSON.parse(event.data);
            this.handleMessage(message);
          } catch (e) {
            console.error('[WebSocket] Failed to parse message:', e);
          }
        };
      } catch (error) {
        reject(error);
      }
    });
  }

  private handleMessage(message: { type: string; data: unknown }): void {
    const handlers = this.handlers.get(message.type);
    if (handlers) {
      handlers.forEach((handler) => handler(message.data));
    }
    // Also call wildcard handlers
    const wildcardHandlers = this.handlers.get('*');
    if (wildcardHandlers) {
      wildcardHandlers.forEach((handler) => handler(message));
    }
  }

  private attemptReconnect(): void {
    if (!this.options.reconnect) return;
    if (this.reconnectAttempts >= this.options.maxReconnectAttempts) {
      console.error('[WebSocket] Max reconnect attempts reached');
      return;
    }

    this.reconnectAttempts++;
    console.log(
      `[WebSocket] Reconnecting (${this.reconnectAttempts}/${this.options.maxReconnectAttempts})...`
    );

    setTimeout(() => {
      this.connect().catch(console.error);
    }, this.options.reconnectInterval);
  }

  on(event: string, handler: MessageHandler): void {
    if (!this.handlers.has(event)) {
      this.handlers.set(event, new Set());
    }
    this.handlers.get(event)!.add(handler);
  }

  off(event: string, handler: MessageHandler): void {
    const handlers = this.handlers.get(event);
    if (handlers) {
      handlers.delete(handler);
    }
  }

  send(type: string, data: unknown): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type, data }));
    } else {
      console.error('[WebSocket] Cannot send - not connected');
    }
  }

  setOnConnect(handler: ConnectionHandler): void {
    this.onConnect = handler;
  }

  setOnDisconnect(handler: ConnectionHandler): void {
    this.onDisconnect = handler;
  }

  setOnError(handler: ErrorHandler): void {
    this.onError = handler;
  }

  disconnect(): void {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
  }

  isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }
}

export const wsClient = new WebSocketClient();
export default wsClient;
