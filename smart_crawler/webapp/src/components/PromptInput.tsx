import React, { useState } from "react";

export default function PromptInput({ onStart }: any) {
  const [prompt, setPrompt] = useState("");
  return (
    <div style={{display:"flex", gap:8}}>
      <input className="prompt" value={prompt} onChange={(e)=>setPrompt(e.target.value)} placeholder="Enter prompt or URL" />
      <button className="button" onClick={() => { if(prompt.trim()){ onStart(prompt.trim()); setPrompt(""); } }}>Start</button>
    </div>
  );
}
