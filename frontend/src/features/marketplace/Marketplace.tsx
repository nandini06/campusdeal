import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { buyerApi, type ListingPage, type PublicListing } from "../../services/buyer";
import { ApiError } from "../../services/auth";
import { useAuth } from "../auth/AuthProvider";

const categories = ["Furniture", "Electronics", "Books", "Appliances", "Other"];
const dollars = (cents: number) => new Intl.NumberFormat("en-US", {
  style: "currency", currency: "USD",
}).format(cents / 100);

function ProductImage({ src, title }: { src?: string; title: string }) {
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [src]);
  const safe = src && (/^https?:\/\//i.test(src) || /^\/(?!\/)/.test(src));
  return <div className="aspect-[4/3] overflow-hidden bg-stone-100">
    {safe && !failed
      ? <img src={src} alt={title} onError={() => setFailed(true)} referrerPolicy="no-referrer"
          className="h-full w-full object-cover" loading="lazy" />
      : <div className="flex h-full items-center justify-center text-sm text-stone-600">No photo available</div>}
  </div>;
}

function ListingCard({ item }: { item: PublicListing }) {
  return <Link to={"/listings/" + item.id} className="overflow-hidden rounded-xl border border-stone-200 bg-white transition hover:border-teal-700 hover:shadow-sm">
    <ProductImage src={item.image_urls[0]} title={item.title} />
    <div className="space-y-1 p-4">
      <p className="text-xl font-semibold text-brand">{dollars(item.asking_price_cents)}</p>
      <h2 className="font-semibold">{item.title}</h2>
      <p className="text-sm text-stone-600">{item.condition} · {item.category}</p>
      <p className="text-xs capitalize text-stone-600">{item.fulfillment_options.join(" / ")}</p>
    </div>
  </Link>;
}

export function Marketplace() {
  const [params, setParams] = useSearchParams();
  const q = params.get("q") ?? "";
  const category = params.get("category") ?? "";
  const requestedOffset = Number(params.get("offset") ?? "0");
  const offset = Number.isInteger(requestedOffset) && requestedOffset >= 0 && requestedOffset <= 100000
    ? requestedOffset : 0;
  const [input, setInput] = useState(q);
  const [page, setPage] = useState<ListingPage | null>(null);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  useEffect(() => setInput(q), [q]);
  useEffect(() => {
    const controller = new AbortController();
    setPage(null); setError("");
    buyerApi.listings(q, category, offset, controller.signal)
      .then(data => { if (!controller.signal.aborted) setPage(data); })
      .catch(err => { if (!controller.signal.aborted) setError(err.message || "Unable to load listings."); });
    return () => controller.abort();
  }, [q, category, offset, retry]);
  function search(event: FormEvent) {
    event.preventDefault();
    setParams({ q: input.trim(), category });
  }
  return <section className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
    <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">Find what you need around campus.</h1>
    <form onSubmit={search} className="mt-6 flex gap-2">
      <input aria-label="Search products" placeholder="Search desks, monitors, textbooks…" maxLength={120}
        value={input} onChange={e => setInput(e.target.value)} className="min-w-0 flex-1 rounded-lg border border-stone-300 bg-white p-3" />
      <button className="rounded-lg bg-brand px-5 font-semibold text-white">Search</button>
    </form>
    <nav aria-label="Product categories" className="mt-5 flex flex-wrap gap-2">
      {["", ...categories].map(name => <button key={name} type="button" aria-pressed={category === name}
        onClick={() => setParams({ q, category: name })}
        className={"rounded-full border px-4 py-2 text-sm " + (category === name ? "border-brand bg-brand text-white" : "border-stone-300 bg-white")}>{name || "All"}</button>)}
    </nav>
    {error ? <div role="alert" className="mt-8 rounded-xl border border-stone-200 bg-white p-6">
      <p>{error}</p><button onClick={() => setRetry(n => n + 1)} className="mt-3 font-semibold text-brand underline">Try again</button>
    </div> : !page ? <p role="status" className="mt-8">Loading listings…</p> : <>
      <p className="my-6 text-sm text-stone-600">{page.total} listings</p>
      {page.items.length ? <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {page.items.map(item => <ListingCard key={item.id} item={item} />)}
      </div> : <p className="rounded-xl border border-stone-200 bg-white p-6">No matching listings. Try another search.</p>}
      <div className="mt-6 flex gap-4">
        <button disabled={offset === 0} onClick={() => setParams({ q, category, offset: String(Math.max(0, offset - 24)) })} className="rounded-lg border px-4 py-2 disabled:opacity-40">Previous</button>
        <button disabled={offset + 24 >= page.total || offset + 24 > 100000} onClick={() => setParams({ q, category, offset: String(offset + 24) })} className="rounded-lg border px-4 py-2 disabled:opacity-40">Next</button>
      </div>
    </>}
  </section>;
}

export function ListingDetails() {
  const { id = "" } = useParams();
  const { user } = useAuth();
  const [item, setItem] = useState<PublicListing | null>(null);
  const [error, setError] = useState("");
  const [index, setIndex] = useState(0);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setItem(null); setError(""); setIndex(0);
    buyerApi.listing(id, controller.signal).then(data => {
      if (!controller.signal.aborted) setItem(data);
    }).catch(err => { if (!controller.signal.aborted) setError(err instanceof ApiError && err.status === 404 ? "Listing not found." : err.message || "Unable to load listing."); });
    return () => controller.abort();
  }, [id, retry]);
  return <section className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
    <Link to="/" className="text-sm font-semibold text-brand underline">Back to marketplace</Link>
    {error ? <div role="alert" className="mt-6"><p>{error}</p><button className="mt-3 text-brand underline" onClick={() => setRetry(n => n + 1)}>Try again</button></div>
      : !item ? <p role="status" className="mt-6">Loading product…</p>
      : <div className="mt-6 grid gap-8 md:grid-cols-2">
        <div><div className="overflow-hidden rounded-xl"><ProductImage src={item.image_urls[index]} title={item.title} /></div>
          <div className="mt-3 flex flex-wrap gap-2">{item.image_urls.map((_, i) => <button key={i} aria-pressed={i === index} onClick={() => setIndex(i)} className="rounded border px-3 py-1 text-sm">Photo {i + 1}</button>)}</div>
        </div>
        <div className="space-y-4">
          <p className="text-sm text-stone-600">{item.category} · {item.condition}</p>
          <h1 className="text-3xl font-semibold">{item.title}</h1>
          <p className="text-3xl font-bold text-brand">{dollars(item.asking_price_cents)}</p>
          <p className="whitespace-pre-wrap break-words">{item.description}</p>
          <h2 className="font-semibold">Pickup and delivery</h2>
          <p className="capitalize">{item.fulfillment_options.join(" / ") || "Not specified"}</p>
          {user?.id !== item.seller_id && <Link to={user ? "/buyer/preferences" : "/login"} className="inline-block rounded-lg bg-brand px-5 py-3 font-semibold text-white">{user ? "Set buyer preferences" : "Sign in to set preferences"}</Link>}
          <p className="text-sm text-stone-600">AI negotiation will be available in a later release.</p>
        </div>
      </div>}
  </section>;
}
