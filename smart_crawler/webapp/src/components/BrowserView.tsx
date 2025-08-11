import React from "react";

export default function BrowserView({ b64 }: any) {
  if (!b64) {
    return <div style={{padding:20,color:"#666"}}>No live frame yet</div>;
  }
  return <img className="frame-img" src={`data:image/png;base64,${b64}`} alt="frame" />;
}
