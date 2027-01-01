import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { buyerApi, type BuyerConstraints, type Fulfillment } from "../../services/buyer";
import { useAuth } from "../auth/AuthProvider";

type WindowInput = { start: string; end: string };
const field = "w-full rounded-lg border border-stone-300 bg-white px-3 py-2";
const toUTCInput = (value: string) => new Date(value).toISOString().slice(0, 16);
function cents(value: string) {
  if (!/^\d+(\.\d{1,2})?$/.test(value)) throw new Error("Enter a dollar amount with up to two decimals.");
  const [whole, fraction = ""] = value.split(".");
  const result = Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
  if (!Number.isSafeInteger(result) || result > 100_000_000) throw new Error("Budget is too large.");
  return result;
}

export function PreferencesPage() {
  const { user, loading, error, reload } = useAuth();
  if (loading) return <p role="status" className="p-6">Checking your session…</p>;
  if (error) return <div role="alert" className="p-6">{error} <button onClick={reload} className="underline">Retry</button></div>;
  if (!user) return <section className="mx-auto max-w-xl p-6"><h1 className="text-2xl font-semibold">Buyer preferences</h1><Link to="/login" className="text-brand underline">Sign in to manage your preferences</Link></section>;
  return <PreferencesForm key={user.id} />;
}

function PreferencesForm() {
  const [preferred, setPreferred] = useState("");
  const [maximum, setMaximum] = useState("");
  const [fulfillment, setFulfillment] = useState<Fulfillment[]>(["pickup"]);
  const [windows, setWindows] = useState<WindowInput[]>([]);
  const [instructions, setInstructions] = useState("");
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setLoading(true); setLoadError("");
    buyerApi.preferences(controller.signal).then(data => {
      if (controller.signal.aborted || !data) return;
      setPreferred((data.preferred_price_cents / 100).toFixed(2));
      setMaximum((data.max_price_cents / 100).toFixed(2));
      setFulfillment(data.allowed_fulfillment);
      setWindows(data.availability.map(w => ({ start: toUTCInput(w.start), end: toUTCInput(w.end) })));
      setInstructions(data.instructions ?? "");
    }).catch(err => { if (!controller.signal.aborted) setLoadError(err.message || "Could not load preferences."); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [retry]);

  async function submit(event: FormEvent) {
    event.preventDefault(); setError(""); setSaved(false);
    try {
      const preferred_price_cents = cents(preferred), max_price_cents = cents(maximum);
      if (preferred_price_cents > max_price_cents) throw new Error("Preferred price must not exceed maximum budget.");
      if (!fulfillment.length) throw new Error("Choose at least one fulfillment option.");
      const availability = windows.map(w => {
        const start = new Date(w.start + "Z"), end = new Date(w.end + "Z");
        if (!Number.isFinite(start.getTime()) || !Number.isFinite(end.getTime()) || start >= end)
          throw new Error("Each availability window needs an end after its start.");
        return { start: start.toISOString(), end: end.toISOString() };
      });
      const data: BuyerConstraints = { preferred_price_cents, max_price_cents, allowed_fulfillment: fulfillment, availability, instructions };
      setBusy(true);
      await buyerApi.save(data);
      setSaved(true);
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to save preferences."); }
    finally { setBusy(false); }
  }
  return <section className="mx-auto max-w-2xl px-4 py-10 sm:px-6">
    <Link to="/" className="text-sm text-brand underline">Back to marketplace</Link>
    <h1 className="mt-4 text-3xl font-semibold">Buyer preferences</h1>
    <p className="mt-2 text-stone-600">Your budget, availability and instructions are private. They will guide your buyer agent when negotiations launch.</p>
    {loading ? <p role="status" className="mt-6">Loading preferences…</p> : loadError ? <div role="alert" className="mt-6">{loadError} <button onClick={() => setRetry(n => n + 1)} className="text-brand underline">Retry</button></div> :
      <form onSubmit={submit} onChange={() => setSaved(false)} className="mt-6 space-y-6 rounded-xl border border-stone-200 bg-white p-5">
        <fieldset disabled={busy} className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="space-y-1 font-medium"><span>Preferred price ($)</span><input required inputMode="decimal" value={preferred} onChange={e => setPreferred(e.target.value)} className={field} /></label>
            <label className="space-y-1 font-medium"><span>Maximum budget ($)</span><input required inputMode="decimal" value={maximum} onChange={e => setMaximum(e.target.value)} className={field} /></label>
          </div>
          <fieldset><legend className="font-semibold">Allowed fulfillment options</legend>
            <div className="mt-2 flex gap-4">{(["pickup", "delivery"] as Fulfillment[]).map(option => <label key={option} className="flex items-center gap-2 capitalize"><input type="checkbox" checked={fulfillment.includes(option)} onChange={e => setFulfillment(old => e.target.checked ? [...old, option] : old.filter(x => x !== option))} />{option}</label>)}</div>
          </fieldset>
          <fieldset className="space-y-3"><legend className="font-semibold">Availability windows (UTC)</legend>
            <p className="text-sm text-stone-600">Enter times in UTC. An empty list means no availability has been configured.</p>
            {windows.map((window, i) => <div key={i} className="rounded-lg border border-stone-200 p-3">
              <div className="grid gap-3 sm:grid-cols-2">{(["start", "end"] as const).map(part => <label key={part} className="text-sm capitalize">{part}<input required type="datetime-local" aria-label={part + " window " + (i + 1) + " UTC"} value={window[part]} onChange={e => setWindows(old => old.map((w, j) => i === j ? {...w, [part]: e.target.value} : w))} className={field} /></label>)}</div>
              <button type="button" className="mt-2 text-sm text-brand underline" onClick={() => { setWindows(old => old.filter((_, j) => i !== j)); setSaved(false); }}>Remove window {i + 1}</button>
            </div>)}
            <button type="button" disabled={windows.length >= 30} onClick={() => { setWindows(old => [...old, {start: "", end: ""}]); setSaved(false); }} className="rounded-lg border px-3 py-2 disabled:opacity-40">Add availability window</button>
          </fieldset>
          <label className="block space-y-1 font-medium"><span>Negotiation instructions</span><textarea maxLength={2000} rows={4} placeholder="I prefer pickup if it saves money…" value={instructions} onChange={e => setInstructions(e.target.value)} className={field} /></label>
        </fieldset>
        {error && <p role="alert" className="text-red-700">{error}</p>}
        {saved && <p role="status" className="text-brand">Preferences saved.</p>}
        <button disabled={busy} className="rounded-lg bg-brand px-5 py-3 font-semibold text-white disabled:opacity-60">{busy ? "Saving…" : "Save preferences"}</button>
      </form>}
  </section>;
}
