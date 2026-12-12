import { useEffect, useState, type FormEvent } from "react";
import { request } from "./api";
import { EventBoard, MyBookings } from "./Tickets";
import { AdminDashboard } from "./AdminDashboard";

function hasStaffClaim(token: string) {
  try {
    const payload = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
    return JSON.parse(atob(payload)).is_staff === true;
  } catch { return false; }
}

function AuthForm({ onLogin, notice }: { onLogin: (value: string) => void; notice: string }) {
  const [register, setRegister] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const credentials = { username: String(data.get("username")).trim(), password: String(data.get("password")) };
    setBusy(true);
    setError("");
    try {
      if (register) {
        await request("auth/register", "", credentials);
        setRegister(false);
      }
      const result = await request<{ access: string }>("auth/login", "", credentials);
      onLogin(result.access);
    } catch (err) { setError((err as Error).message); }
    finally { setBusy(false); }
  }
  return <main className="auth-layout">
    <section className="auth-panel">
      <h1>{register ? "Create an account" : "Sign in"}</h1>
      <p className="muted">Book event tickets and manage your reservations.</p>
      {(error || notice) && <p role="alert">{error || notice}</p>}
      <form onSubmit={submit}>
        <label>Username<input name="username" autoComplete="username" required /></label>
        <label>Password<input name="password" type="password"
          autoComplete={register ? "new-password" : "current-password"} required /></label>
        <button disabled={busy}>{busy ? "Please wait…" : register ? "Register and sign in" : "Sign in"}</button>
      </form>
      <button type="button" className="text-button" disabled={busy}
        onClick={() => { setRegister(!register); setError(""); }}>
        {register ? "Back to sign in" : "Create an account"}
      </button>
    </section>
  </main>;
}

export function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem("ticket-access") || "");
  const [page, setPage] = useState<"events" | "bookings" | "admin">("events");
  const [notice, setNotice] = useState("");
  function signOut(message = "") {
    sessionStorage.removeItem("ticket-access");
    setToken(""); setPage("events"); setNotice(message);
  }
  useEffect(() => {
    const expired = () => signOut("Your session expired. Please sign in again.");
    window.addEventListener("ticket-session-expired", expired);
    return () => window.removeEventListener("ticket-session-expired", expired);
  }, []);
  return <>
    <header><div className="header-inner"><span className="brand">Ticket Desk</span>
      {token && <nav aria-label="Main navigation">
        <button aria-current={page === "events" ? "page" : undefined} onClick={() => setPage("events")}>Events</button>
        <button aria-current={page === "bookings" ? "page" : undefined} onClick={() => setPage("bookings")}>My Bookings</button>
        {hasStaffClaim(token) && <button aria-current={page === "admin" ? "page" : undefined}
          onClick={() => setPage("admin")}>Manage events</button>}
        <button onClick={() => signOut()}>Sign out</button>
      </nav>}
    </div></header>
    {!token ? <AuthForm notice={notice} onLogin={value => {
      sessionStorage.setItem("ticket-access", value); setToken(value); setNotice("");
    }} /> : page === "admin" && hasStaffClaim(token) ? <AdminDashboard token={token} />
      : page === "bookings" ? <MyBookings token={token} /> : <EventBoard token={token} />}
  </>;
}
