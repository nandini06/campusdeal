import React, { useState } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Link, Route, Routes, useNavigate } from "react-router-dom";
import { AccountPage, AuthPage } from "./features/auth/AuthPages";
import { AuthProvider, useAuth } from "./features/auth/AuthProvider";
import { Marketplace, ListingDetails } from "./features/marketplace/Marketplace";
import { PreferencesPage } from "./features/buyer/Preferences";
import "./styles.css";

function Header() {
  const { user, loading, error, logout, reload } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [logoutError, setLogoutError] = useState("");
  async function signOut() {
    setBusy(true); setLogoutError("");
    try { await logout(); navigate("/login"); }
    catch { setLogoutError("Unable to sign out. Please try again."); }
    finally { setBusy(false); }
  }
  return <header className="border-b border-stone-200 bg-white">
    <nav aria-label="Main" className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6">
      <Link to="/" className="text-xl font-bold tracking-tight text-brand sm:text-2xl">CampusDeal</Link>
      {error && <button onClick={reload} className="text-sm font-semibold text-brand underline">Retry session</button>}
      {!loading && !error && <div className="flex items-center gap-2 text-sm sm:gap-5">
        {user ? <>
          <Link to="/buyer/preferences" className="font-semibold text-brand hover:underline">Buyer preferences</Link>
          <Link to="/account" className="font-semibold text-brand hover:underline">My account</Link>
          <button disabled={busy} onClick={signOut} className="rounded-lg border border-stone-300 px-3 py-2 font-medium hover:bg-stone-50 disabled:opacity-60">{busy ? "Signing out…" : "Sign out"}</button>
        </> : <>
          <Link to="/login" className="font-semibold text-brand hover:underline">Sign in</Link>
          <Link to="/register" className="rounded-lg bg-brand px-3 py-2 font-semibold text-white hover:bg-teal-900">Join CampusDeal</Link>
        </>}
      </div>}
    </nav>
    {logoutError && <p role="alert" className="mx-auto max-w-5xl px-6 pb-4 text-sm text-red-700">{logoutError}</p>}
  </header>;
}

function App() {
  return <BrowserRouter><AuthProvider><Header /><main><Routes>
    <Route path="/" element={<Marketplace />} />
    <Route path="/listings/:id" element={<ListingDetails />} />
    <Route path="/buyer/preferences" element={<PreferencesPage />} />
    <Route path="/login" element={<AuthPage key="login" mode="login" />} />
    <Route path="/register" element={<AuthPage key="register" mode="register" />} />
    <Route path="/account" element={<AccountPage />} />
    <Route path="*" element={<section className="mx-auto max-w-5xl px-6 py-16"><h1 className="text-2xl font-semibold">Page not found</h1><Link className="mt-4 inline-block text-brand underline" to="/">Return home</Link></section>} />
  </Routes></main></AuthProvider></BrowserRouter>;
}

createRoot(document.getElementById("root")!).render(<React.StrictMode><App /></React.StrictMode>);

