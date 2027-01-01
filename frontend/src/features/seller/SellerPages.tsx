import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import { SessionStatus } from "../auth/AuthPages";
import { useAuth } from "../auth/AuthProvider";
import { sellerApi, type Category, type Condition, type ListingCreate, type OwnedListing } from "../../services/listings";

const categories: Category[] = ["Furniture", "Electronics", "Books", "Appliances", "Other"];
const conditions: Condition[] = ["New", "Like new", "Good", "Fair", "Poor"];
const money = (cents: number) => new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(cents / 100);
const input = "mt-1.5 w-full rounded-lg border border-stone-300 bg-white px-3 py-2.5 text-sm text-stone-900 focus:border-brand focus:ring-2 focus:ring-teal-100";
const primary = "inline-flex items-center justify-center rounded-lg bg-brand px-4 py-2.5 text-sm font-semibold text-white hover:bg-teal-900 disabled:cursor-not-allowed disabled:opacity-50";
const secondary = "inline-flex items-center justify-center rounded-lg border border-stone-300 bg-white px-4 py-2.5 text-sm font-semibold text-stone-800 hover:border-brand disabled:opacity-50";
const panel = "rounded-2xl border border-stone-200 bg-white p-5 sm:p-7 shadow-sm";
type WindowInput = { start: string; end: string };

function err(e: unknown): string {
  return e instanceof Error ? e.message : "Something went wrong. Please try again.";
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return <label className="block text-sm font-semibold text-stone-800">{label}{children}</label>;
}

function Alert({ text }: { text: string }) {
  return <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">{text}</p>;
}

function Protected({ children }: { children: ReactNode }) {
  const auth = useAuth();
  if (auth.loading || auth.error) return <SessionStatus />;
  if (!auth.user) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function Photo({ src, title }: { src?: string; title: string }) {
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [src]);
  return <div className="aspect-[4/3] overflow-hidden rounded-lg bg-stone-100">
    {src && !failed ? <img src={src} alt={title} onError={() => setFailed(true)} className="h-full w-full object-cover" /> :
      <div className="grid h-full place-items-center px-3 text-sm text-stone-500">No photo available</div>}
  </div>;
}

export function MyListingsPage() {
  return <Protected><MyListings /></Protected>;
}

function MyListings() {
  const [items, setItems] = useState<OwnedListing[] | null>(null);
  const [error, setError] = useState("");
  const [reload, setReload] = useState(0);
  const [confirm, setConfirm] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    setError(""); setItems(null);
    sellerApi.mine(controller.signal).then(data => {
      if (!controller.signal.aborted) setItems(data);
    }).catch(e => { if (!controller.signal.aborted) setError(err(e)); });
    return () => controller.abort();
  }, [reload]);

  async function remove(item: OwnedListing) {
    setBusy(true); setError("");
    try {
      await sellerApi.remove(item.id);
      setItems(previous => previous?.filter(x => x.id !== item.id) ?? []);
      setConfirm(null);
    } catch (e) { setError(err(e)); }
    finally { setBusy(false); }
  }

  return <section className="mx-auto max-w-6xl px-4 py-9 sm:px-6 sm:py-12">
    <div className="flex flex-wrap items-center justify-between gap-4">
      <div><h1 className="text-3xl font-semibold tracking-tight">My listings</h1>
        <p className="mt-2 text-sm text-stone-600">Manage your products, photos and selling preferences.</p></div>
      <Link to="/sell" className={primary}>+ Sell a product</Link>
    </div>
    {error && <div className="mt-5"><Alert text={error} />{!items && <button className={secondary + " mt-2"} onClick={() => setReload(x => x + 1)}>Retry</button>}</div>}
    {!items && !error && <p className="mt-8" role="status">Loading your listings…</p>}
    {items?.length === 0 && <div className={panel + " mt-7 text-center py-12"}>
      <h2 className="text-xl font-semibold">Nothing listed yet</h2>
      <p className="mt-2 text-stone-600">Give your unused items a second home.</p>
      <Link to="/sell" className={primary + " mt-5"}>Create your first listing</Link>
    </div>}
    {!!items?.length && <div className="mt-7 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
      {items.map(item => <article key={item.id} className={panel + " flex flex-col gap-3 !p-4"}>
        <Photo src={item.image_urls[0]} title={item.title} />
        <div className="flex flex-wrap items-center justify-between gap-3"><p className="text-xl font-semibold text-brand">{money(item.asking_price_cents)}</p>
          <span className="rounded-full bg-stone-100 px-3 py-1 text-xs font-semibold capitalize">{item.status.toLowerCase()}</span></div>
        <h2 className="font-semibold break-words">{item.title}</h2>
        <p className="text-sm text-stone-600">{item.category} · {item.condition}</p>
        {item.status === "ACTIVE" ? <div className="mt-auto flex flex-wrap gap-2 pt-2">
          <Link to={"/my-listings/" + item.id + "/edit"} className={secondary + " flex-1"}>Edit listing</Link>
          <button disabled={busy} onClick={() => setConfirm(item.id)} className="rounded-lg border border-red-200 px-3 py-2 text-sm font-semibold text-red-700">Delete</button>
        </div> : <p className="mt-auto text-sm text-stone-600">This listing cannot be edited or deleted.</p>}
        {confirm === item.id && <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm">
          <p>Remove this listing from the marketplace?</p>
          <div className="mt-3 flex flex-wrap gap-2"><button disabled={busy} className="rounded-lg bg-red-700 px-3 py-2 font-semibold text-white" onClick={() => remove(item)}>{busy ? "Deleting…" : "Confirm delete"}</button>
            <button disabled={busy} className={secondary} onClick={() => setConfirm(null)}>Cancel</button></div>
        </div>}
      </article>)}
    </div>}
  </section>;
}

function localInput(iso: string) {
  const date = new Date(iso);
  // Convert UTC server timestamps to a datetime-local value in the device timezone.
  return new Date(date.getTime() - date.getTimezoneOffset() * 60_000).toISOString().slice(0, 16);
}

function cents(value: string) {
  if (!/^\d+(\.\d{1,2})?$/.test(value)) throw new Error("Enter a valid dollar amount with up to two decimal places.");
  const [whole, fraction = ""] = value.split(".");
  const result = Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
  if (!Number.isSafeInteger(result) || result > 100_000_000) throw new Error("Price is out of range.");
  return result;
}

export function SellProductPage() {
  return <Protected><ListingForm /></Protected>;
}

export function EditListingPage() {
  const { id = "" } = useParams();
  return <Protected><EditListing key={id} id={id} /></Protected>;
}

function EditListing({ id }: { id: string }) {
  const [item, setItem] = useState<OwnedListing | null>(null);
  const [error, setError] = useState("");
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setError(""); setItem(null);
    sellerApi.get(id, controller.signal).then(data => {
      if (!controller.signal.aborted) setItem(data);
    }).catch(e => { if (!controller.signal.aborted) setError(err(e)); });
    return () => controller.abort();
  }, [id, revision]);
  if (error) return <section className="mx-auto max-w-xl px-4 py-12"><Alert text={error} /><button className={secondary + " mt-4"} onClick={() => setRevision(x => x + 1)}>Retry</button> <Link to="/my-listings" className={secondary}>Back to listings</Link></section>;
  if (!item) return <p role="status" className="mx-auto max-w-xl px-4 py-12">Loading listing…</p>;
  if (item.status !== "ACTIVE") return <section className="mx-auto max-w-xl px-4 py-12"><Alert text="Only active listings can be edited." /><Link to="/my-listings" className={secondary + " mt-4"}>Back to listings</Link></section>;
  return <ListingForm initial={item} onSaved={setItem} />;
}

function ListingForm({ initial, onSaved }: { initial?: OwnedListing; onSaved?: (next: OwnedListing) => void }) {
  const navigate = useNavigate();
  const [title, setTitle] = useState(initial?.title ?? "");
  const [description, setDescription] = useState(initial?.description ?? "");
  const [category, setCategory] = useState<Category>((initial?.category as Category) ?? "Furniture");
  const [condition, setCondition] = useState<Condition>((initial?.condition as Condition) ?? "Good");
  const [asking, setAsking] = useState(initial ? (initial.asking_price_cents / 100).toFixed(2) : "");
  const [minimum, setMinimum] = useState(initial ? (initial.constraints.minimum_price_cents / 100).toFixed(2) : "");
  const [pickup, setPickup] = useState(initial?.fulfillment_options.includes("pickup") ?? true);
  const [delivery, setDelivery] = useState(initial?.fulfillment_options.includes("delivery") ?? false);
  const [instructions, setInstructions] = useState(initial?.constraints.instructions ?? "");
  const [windows, setWindows] = useState<WindowInput[]>(() => initial?.constraints.availability.map(w => ({
    start: localInput(w.start), end: localInput(w.end),
  })) ?? []);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [imageBusy, setImageBusy] = useState(false);

  function changeWindow(index: number, field: keyof WindowInput, value: string) {
    setWindows(items => items.map((w, i) => i === index ? { ...w, [field]: value } : w));
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError(""); setMessage(""); setBusy(true);
    try {
      const amount = cents(asking), floor = cents(minimum);
      if (floor > amount) throw new Error("Minimum price must not exceed asking price.");
      if (!pickup && !delivery) throw new Error("Choose at least one fulfillment method.");
      if (!title.trim() || !description.trim()) throw new Error("Enter a title and description.");
      const data: ListingCreate = {
        title: title.trim(), description: description.trim(), category, condition, asking_price_cents: amount,
        constraints: {
          minimum_price_cents: floor, allowed_fulfillment: [...(pickup ? ["pickup" as const] : []), ...(delivery ? ["delivery" as const] : [])],
          availability: windows.map(w => {
            const start = new Date(w.start), end = new Date(w.end);
            if (!w.start || !w.end || !Number.isFinite(start.getTime()) || !Number.isFinite(end.getTime()) || end <= start)
              throw new Error("Each availability window needs a start and a later end.");
            return { start: start.toISOString(), end: end.toISOString() };
          }), instructions,
        },
      };
      const result = initial ? await sellerApi.update(initial.id, data) : await sellerApi.create(data);
      if (initial) { onSaved?.(result); setMessage("Listing saved."); }
      else navigate("/my-listings/" + result.id + "/edit", { replace: true });
    } catch (e) { setError(err(e)); }
    finally { setBusy(false); }
  }

  return <section className="mx-auto max-w-5xl px-4 py-8 sm:px-6 sm:py-12">
    <Link to="/my-listings" className="text-sm font-semibold text-brand hover:underline">← My listings</Link>
    <h1 className="mt-4 text-3xl font-semibold tracking-tight">{initial ? "Edit listing" : "Sell a product"}</h1>
    <p className="mt-2 text-sm text-stone-600">{initial ? "Update product information, photos and your private selling preferences." : "Create your product listing. Add photos once it is saved."}</p>
    <div className="mt-7 grid gap-6 lg:grid-cols-[1.3fr_0.8fr] lg:items-start">
      <form onSubmit={submit} className="space-y-5">
        {error && <Alert text={error} />}
        {message && <p role="status" className="rounded-lg bg-teal-50 p-3 text-sm text-brand">{message}</p>}
        <fieldset disabled={busy || imageBusy} className={panel + " space-y-5"}>
          <legend className="sr-only">Product details</legend>
          <h2 className="text-lg font-semibold">Product details</h2>
          <Field label="Product title"><input className={input} maxLength={120} required placeholder="e.g. Study desk with drawers" value={title} onChange={e => setTitle(e.target.value)} /></Field>
          <Field label="Description"><textarea className={input + " min-h-28 resize-y"} maxLength={4000} required placeholder="Share the item's condition, size and useful details." value={description} onChange={e => setDescription(e.target.value)} /></Field>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Category"><select className={input} value={category} onChange={e => setCategory(e.target.value as Category)}>{categories.map(v => <option key={v}>{v}</option>)}</select></Field>
            <Field label="Condition"><select className={input} value={condition} onChange={e => setCondition(e.target.value as Condition)}>{conditions.map(v => <option key={v}>{v}</option>)}</select></Field>
          </div>
          <Field label="Asking price ($)"><input className={input} type="number" min="0" max="1000000" step="0.01" required inputMode="decimal" placeholder="0.00" value={asking} onChange={e => setAsking(e.target.value)} /></Field>
          <fieldset className="space-y-2"><legend className="text-sm font-semibold">Fulfillment options</legend>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" className="accent-teal-800" checked={pickup} onChange={e => setPickup(e.target.checked)} /> Pickup</label>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" className="accent-teal-800" checked={delivery} onChange={e => setDelivery(e.target.checked)} /> Delivery</label>
          </fieldset>
        </fieldset>
        <fieldset disabled={busy || imageBusy} className={panel + " space-y-5"}>
          <legend className="sr-only">Private seller preferences</legend>
          <div><h2 className="text-lg font-semibold">Private seller preferences</h2><p className="mt-1 text-sm text-stone-600">Only you and your authorized seller service can access these settings.</p></div>
          <Field label="Minimum acceptable price ($)"><input className={input} type="number" min="0" max="1000000" step="0.01" required inputMode="decimal" value={minimum} onChange={e => setMinimum(e.target.value)} /></Field>
          <Field label="Negotiation instructions"><textarea className={input + " min-h-24"} maxLength={2000} value={instructions} onChange={e => setInstructions(e.target.value)} placeholder="e.g. Prefer pickup on weekends; flexible on price for a quick sale." /></Field>
          <div className="space-y-3">
            <h3 className="font-semibold text-sm">Availability</h3>
            <p className="text-xs text-stone-600">Enter your device's local time. Empty availability means no confirmed window.</p>
            {windows.map((w, i) => <div key={i} className="space-y-3 rounded-lg border border-stone-200 p-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <Field label={"Start " + (i + 1)}><input className={input} type="datetime-local" required value={w.start} onChange={e => changeWindow(i, "start", e.target.value)} /></Field>
                <Field label={"End " + (i + 1)}><input className={input} type="datetime-local" required value={w.end} onChange={e => changeWindow(i, "end", e.target.value)} /></Field>
              </div>
              <button type="button" className="text-sm font-semibold text-red-700" onClick={() => setWindows(items => items.filter((_, index) => index !== i))}>Remove window {i + 1}</button>
            </div>)}
            <button type="button" disabled={windows.length >= 30} className={secondary} onClick={() => setWindows(items => [...items, { start: "", end: "" }])}>+ Add availability</button>
          </div>
        </fieldset>
        <button className={primary + " w-full"} disabled={busy || imageBusy} type="submit">{busy ? "Saving…" : initial ? "Save changes" : "Create listing & add photos"}</button>
      </form>
      {initial ? <ImageManager item={initial} onSaved={onSaved!} disabled={busy} onBusyChange={setImageBusy} /> :
        <aside className={panel}><h2 className="text-lg font-semibold">Product photos</h2><p className="mt-2 text-sm text-stone-600">Save the listing to upload up to five JPEG, PNG or WebP photos.</p><div className="mt-5"><Photo title="Product photo preview" /></div></aside>}
    </div>
  </section>;
}

function ImageManager({ item, onSaved, disabled, onBusyChange }: { item: OwnedListing; onSaved: (value: OwnedListing) => void; disabled: boolean; onBusyChange: (busy: boolean) => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [inputRevision, setInputRevision] = useState(0);
  useEffect(() => {
    if (!file) { setPreview(""); return; }
    const url = URL.createObjectURL(file);
    setPreview(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  async function upload() {
    if (!file) return;
    setBusy(true); onBusyChange(true); setError("");
    try { onSaved(await sellerApi.upload(item.id, file)); setFile(null); setInputRevision(n => n + 1); }
    catch (e) { setError(err(e)); }
    finally { setBusy(false); onBusyChange(false); }
  }

  async function remove(src: string) {
    setBusy(true); onBusyChange(true); setError("");
    try { onSaved(await sellerApi.removeImage(item.id, src.split("/").at(-1)!)); }
    catch (e) { setError(err(e)); }
    finally { setBusy(false); onBusyChange(false); }
  }

  return <aside className={panel + " space-y-4"}>
    <div><h2 className="text-lg font-semibold">Product photos</h2><p className="mt-1 text-sm text-stone-600">{item.image_urls.length} of 5 photos · JPEG, PNG, WebP · max 5 MiB each</p></div>
    {error && <Alert text={error} />}
    <div className="grid grid-cols-2 gap-3">
      {item.image_urls.map((src, i) => <div key={src} className="space-y-2"><Photo src={src} title={"Product photo " + (i + 1)} />
        <button className="text-xs font-semibold text-red-700" disabled={busy || disabled} onClick={() => remove(src)}>Remove photo {i + 1}</button></div>)}
    </div>
    {item.image_urls.length < 5 && <>
      <Field label="Choose a photo"><input key={inputRevision} type="file" className={input} accept="image/jpeg,image/png,image/webp" disabled={busy || disabled} onChange={e => {
        const selected = e.target.files?.[0] ?? null; setError("");
        if (selected && selected.size > 5 * 1024 * 1024) { setFile(null); setError("Choose an image under 5 MiB."); return; }
        setFile(selected);
      }} /></Field>
      {file && preview && <Photo src={preview} title="Selected photo preview" />}
      <button className={primary + " w-full"} disabled={!file || busy || disabled} onClick={upload}>{busy ? "Working…" : "Upload photo"}</button>
    </>}
  </aside>;
}
