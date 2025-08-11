import React, { useState, useRef } from "react";
import PromptInput from "./PromptInput";
import LogPanel from "./LogPanel";
import BrowserView from "./BrowserView";
import { startTask } from "../services/api";
import { createWS } from "../services/ws";

export default function DirectorLayout({ jwt, setJwt }: any) {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [logs, setLogs] = useState<string[]>([]);
  const [frameB64, setFrameB64] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  const appendLog = (l: string) => setLogs(s => [...s, l]);

  async function handleStart(prompt: string) {
    const res = await startTask(prompt, jwt);
    if (res?.session_id) {
      setSessionId(res.session_id);
      appendLog(`Started session ${res.session_id}`);
      const ws = createWS(res.session_id, jwt);
      ws.onopen = () => appendLog("WS connected");
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === "log") appendLog(msg.line);
          if (msg.type === "frame") setFrameB64(msg.b64);
          if (msg.type === "status") appendLog(`STATUS: ${JSON.stringify(msg)}`);
        } catch (e) {
          console.error(e);
        }
      };
      ws.onclose = () => appendLog("WS closed");
      wsRef.current = ws;
    } else {
      appendLog("Failed to start task");
    }
  }

  return (
    <div style={{height:"100%"}}>
      <div className="header">
        <div style={{flex:1}}>Director</div>
        <div>{jwt ? "Signed-in" : "Guest"}</div>
      </div>

      <div className="container">
        <div className="left">
          <div style={{padding:8}}>
            <PromptInput onStart={handleStart} />
          </div>
          <div className="log-area">
            <LogPanel logs={logs} />
          </div>
        </div>
        <div className="right">
          <BrowserView b64={frameB64} />
        </div>
      </div>
    </div>
  );
}
