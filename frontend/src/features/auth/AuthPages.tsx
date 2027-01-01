import { useState, type FormEvent, type ReactNode } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "./AuthProvider";

const inputClass = "mt-1.5 w-full rounded-xl border border-stone-300 bg-white px-3.5 py-3 text-sm outline-none placeholder:text-stone-400 focus:border-brand focus:ring-2 focus:ring-teal-100";
const primaryClass = "w-full rounded-xl bg-brand px-5 py-3 font-semibold text-white transition hover:bg-teal-900 disabled:cursor-not-allowed disabled:opacity-60";
const linkClass = "font-semibold text-brand underline-offset-4 hover:underline";

function Field({ label, children }: { label: string; children: ReactNode }) {
  return <label className="block text-sm font-medium text-stone-800">{label}{children}</label>;
}

function Notice({ text }: { text: string }) {
  return <p role="alert" className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800">{text}</p>;
}

function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : "Unable to complete your request. Please try again.";
}

function AuthLayout({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  return <section className="mx-auto grid max-w-5xl gap-8 px-4 py-8 sm:px-6 sm:py-14 lg:grid-cols-[0.85fr_1fr] lg:gap-14 lg:py-20">
    <aside className="relative flex flex-col justify-between overflow-hidden rounded-3xl bg-brand p-8 text-white sm:p-10">
      <div>
        <span className="inline-flex items-center gap-2 text-sm font-semibold text-teal-100">
          <svg aria-hidden="true" width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M3 9 12 4l9 5-9 5-9-5Z"/><path d="M6 11v6c3 3 9 3 12 0v-6M21 9v7"/></svg>
          CampusDeal
        </span>
        <h2 className="mt-10 max-w-xs text-3xl font-semibold leading-tight tracking-tight sm:text-4xl">Good things find a second home.</h2>
        <p className="mt-5 max-w-sm text-sm leading-7 text-teal-50">Connect with your university community to buy and sell everyday essentials.</p>
      </div>
    </aside>
    <div className="mx-auto w-full max-w-lg rounded-3xl border border-stone-200 bg-white p-6 shadow-sm sm:p-10">
      <h1 className="text-3xl font-semibold tracking-tight text-stone-900">{title}</h1>
      <p className="mb-7 mt-2 text-sm leading-relaxed text-stone-600">{subtitle}</p>
      {children}
    </div>
  </section>;
}

export function AuthPage({ mode }: { mode: "login" | "register" }) {
  const auth = useAuth();
  const navigate = useNavigate();
  const registering = mode === "register";
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const email = String(data.get("email")).trim();
    const password = String(data.get("password"));
    setBusy(true);
    setError("");
    try {
      if (registering) await auth.register({
        email, password, display_name: String(data.get("display_name")).trim(),
        campus: String(data.get("campus")).trim(),
      });
      else await auth.login({ email, password });
      navigate("/account", { replace: true });
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }

  if (auth.loading) return <SessionStatus />;
  if (auth.error) return <SessionStatus />;
  if (auth.user) return <Navigate to="/account" replace />;

  return <AuthLayout title={registering ? "Create your account" : "Welcome back"}
    subtitle={registering ? "Join your campus community and make the most of student life." : "Sign in to your CampusDeal account."}>
    <form onSubmit={submit} className="space-y-5">
      {error && <Notice text={error} />}
      {registering && <>
        <Field label="Full name"><input className={inputClass} name="display_name" autoComplete="name" required maxLength={100} placeholder="Your name" /></Field>
        <Field label="University or college"><input className={inputClass} name="campus" autoComplete="organization" required maxLength={120} placeholder="e.g. University of Florida" /></Field>
      </>}
      <Field label="Email address"><input className={inputClass} type="email" name="email" autoComplete="email" maxLength={254} required placeholder="you@university.edu" /></Field>
      <div>
        <label htmlFor="password" className="text-sm font-medium text-stone-800">Password</label>
        <div className="relative">
          <input id="password" className={inputClass + " pr-16"} type={showPassword ? "text" : "password"} name="password"
            autoComplete={registering ? "new-password" : "current-password"} required minLength={registering ? 12 : 1} maxLength={128} aria-describedby={registering ? "password-help" : undefined} />
          <button type="button" onClick={() => setShowPassword(!showPassword)} className="absolute right-3 top-4 text-sm font-medium text-brand" aria-label={showPassword ? "Hide password" : "Show password"}>{showPassword ? "Hide" : "Show"}</button>
        </div>
        {registering && <p id="password-help" className="mt-2 text-xs text-stone-600">Use at least 12 characters.</p>}
      </div>
      <button className={primaryClass} disabled={busy} type="submit">{busy ? "Please wait…" : registering ? "Create account" : "Sign in"}</button>
    </form>
    <p className="mt-7 text-center text-sm text-stone-600">
      {registering ? "Already have an account? " : "New to CampusDeal? "}
      <Link className={linkClass} to={registering ? "/login" : "/register"}>{registering ? "Sign in" : "Create an account"}</Link>
    </p>
  </AuthLayout>;
}

export function SessionStatus() {
  const auth = useAuth();
  return <div className="mx-auto max-w-lg px-6 py-16" role="status">
    {auth.error ? <><Notice text={auth.error} /><button className={primaryClass + " mt-4"} onClick={auth.reload}>Retry</button></> : "Checking your session…"}
  </div>;
}

export function AccountPage() {
  const auth = useAuth();
  if (auth.loading || auth.error) return <SessionStatus />;
  if (!auth.user) return <Navigate to="/login" replace />;
  return <ProfileForm key={auth.user.id} />;
}

function ProfileForm() {
  const auth = useAuth();
  const user = auth.user!;
  const [name, setName] = useState(user.display_name);
  const [campus, setCampus] = useState(user.campus);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const changed = name.trim() !== user.display_name || campus.trim() !== user.campus;

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true); setError(""); setMessage("");
    try {
      await auth.update({ display_name: name.trim(), campus: campus.trim() });
      setName(name.trim()); setCampus(campus.trim());
      setMessage("Profile updated.");
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }

  return <section className="mx-auto max-w-2xl px-4 py-10 sm:px-6 sm:py-16">
    <Link to="/" className="text-sm font-semibold text-brand">← Marketplace</Link>
    <h1 className="mt-5 text-3xl font-semibold tracking-tight">My account</h1>
    <p className="mt-2 text-sm text-stone-600">Manage your profile and campus affiliation.</p>
    <form className="mt-7 space-y-5 rounded-3xl border border-stone-200 bg-white p-6 shadow-sm sm:p-8" onSubmit={save}>
      <div className="flex items-center gap-4 border-b border-stone-200 pb-6">
        <div aria-hidden="true" className="grid size-14 place-items-center rounded-full bg-teal-100 text-xl font-semibold text-brand">{user.display_name.charAt(0).toUpperCase()}</div>
        <div className="min-w-0"><p className="font-semibold break-words">{user.display_name}</p><p className="text-sm text-stone-600 break-all">{user.email}</p></div>
      </div>
      {error && <Notice text={error} />}
      {message && <p role="status" className="rounded-xl bg-teal-50 p-3 text-sm text-brand">{message}</p>}
      <Field label="Full name"><input className={inputClass} required maxLength={100} autoComplete="name" value={name} onChange={(e) => { setName(e.target.value); setMessage(""); }} /></Field>
      <Field label="University or college"><input className={inputClass} required maxLength={120} autoComplete="organization" value={campus} onChange={(e) => { setCampus(e.target.value); setMessage(""); }} /></Field>
      <p className="text-xs text-stone-600">Campus affiliation is self-reported.</p>
      <button className={primaryClass} disabled={busy || !changed} type="submit">{busy ? "Saving…" : "Save changes"}</button>
    </form>
  </section>;
}
