import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./styles.css";

function App() {
  const [status, setStatus] = useState("Checking API…");
  useEffect(() => {
    const controller = new AbortController();
    fetch("/api/v1/health", { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok || (await response.json()).status !== "ok") throw new Error();
        setStatus("API connected");
      })
      .catch(() => { if (!controller.signal.aborted) setStatus("API unavailable"); });
    return () => controller.abort();
  }, []);
  return <main className="mx-auto max-w-5xl px-6 py-12">
    <header className="border-b border-slate-200 pb-5 font-bold text-2xl text-teal-800">CampusDeal</header>
    <section className="py-16">
      <p className="text-sm font-medium text-teal-800">Campus marketplace</p>
      <h1 className="mt-3 text-4xl font-semibold tracking-tight">Find what you need around campus.</h1>
      <p className="mt-4 max-w-xl text-slate-600">Buy and sell second-hand items with student-controlled AI negotiation. Marketplace features are under development.</p>
      <p role="status" className="mt-8 text-sm text-slate-600">{status}</p>
    </section>
  </main>;
}

createRoot(document.getElementById("root")!).render(<React.StrictMode><App /></React.StrictMode>);
