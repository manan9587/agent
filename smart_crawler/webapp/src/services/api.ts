// api.ts
export async function startTask(prompt: string, jwt?: string | null) {
  const res = await fetch("/api/start-task", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(jwt ? { "Authorization": `Bearer ${jwt}` } : {})
    },
    body: JSON.stringify({ prompt })
  });
  return await res.json();
}