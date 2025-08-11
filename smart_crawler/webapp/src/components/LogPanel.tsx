import React, { useEffect, useRef } from "react";

export default function LogPanel({ logs }: any) {
  const endRef = useRef<HTMLDivElement|null>(null);
  useEffect(() => {
    if (endRef.current) endRef.current.scrollIntoView({ behavior: "smooth" });
  }, [logs]);
  return (
    <div>
      {logs.map((l:string, i:number)=> <div key={i} style={{padding:"4px 0"}}>{l}</div>)}
      <div ref={endRef} />
    </div>
  );
}
