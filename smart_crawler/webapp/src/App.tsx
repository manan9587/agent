import React, { useState } from "react";
import DirectorLayout from "./components/DirectorLayout";

export default function App() {
  const [jwt, setJwt] = useState<string | null>(null);
  return (
    <div style={{height:"100vh"}}>
      <DirectorLayout jwt={jwt} setJwt={setJwt} />
    </div>
  );
}
