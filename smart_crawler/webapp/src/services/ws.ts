// ws.ts
export function createWS(sessionId: string, jwt?: string | null) {
  // Use the current host and protocol for WebSocket connection
  const protocol = window.location.protocol === "https:" ? "wss" : "ws";
  const host = window.location.host;
  // No JWT needed for your backend, but you can add as query param if required
  const url = `${protocol}://${host}/ws/${sessionId}`;
  return new WebSocket(url);
}