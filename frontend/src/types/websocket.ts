export type WebSocketConnectionStatus = 'connecting' | 'connected' | 'disconnected' | 'error';

export interface WebSocketEventMessage<T = any> {
  event: string;
  data: T;
  session_id?: string;
}
