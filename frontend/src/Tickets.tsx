import { useState, type FormEvent } from "react";
import { dateTime, money, request, useList, useNow, type Booking, type TicketEvent } from "./api";

function EventCard({ event, now, onBook, busy }: {
  event: TicketEvent; now: number; onBook: (quantity: number) => void; busy: boolean;
}) {
  const [quantity, setQuantity] = useState("1");
  const count = Number(quantity);
  const started = new Date(event.starts_at).getTime() <= now;
  const soldOut = event.available_seats === 0;
  const valid = Number.isSafeInteger(count) && count >= 1 && count <= event.available_seats;
  return <article className="ticket">
    <div className="ticket-main">
      <p className="category">{event.category}</p><h2>{event.name}</h2>
      <p>{event.venue}</p><time dateTime={event.starts_at}>{dateTime(event.starts_at)}</time>
    </div>
    <div className="ticket-stub">
      <p><strong>{money(event.ticket_price)}</strong> / ticket</p>
      <p className="muted">{event.available_seats} seats available</p>
      {!started && !soldOut && <label>Tickets<input type="number" min="1" step="1"
        max={event.available_seats} value={quantity} onChange={e => setQuantity(e.target.value)} /></label>}
      <button disabled={!valid || started || soldOut || busy} onClick={() => onBook(count)}>
        {started ? "Event started" : soldOut ? "Sold out" : valid ? `Book · ${money(count * Number(event.ticket_price))}` : "Choose ticket quantity"}
      </button>
    </div>
  </article>;
}

function Filters({ onApply }: { onApply: (value: string) => void }) {
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const query = new URLSearchParams();
    for (const [key, value] of new FormData(e.currentTarget)) {
      if (String(value).trim()) query.set(key, String(value).trim());
    }
    onApply(query.toString());
  }
  return <form className="filters" onSubmit={submit} onReset={() => onApply("")}>
    <div className="filter-row">
      <label>Event name<input name="name" type="search" /></label>
      <label>Venue<input name="venue" type="search" /></label>
      <button>Search</button><button className="secondary" type="reset">Clear</button>
    </div>
    <details><summary>Category, dates and price</summary><div className="filter-grid">
      <label>Category<input name="category" /></label>
      <label>From date (UTC)<input type="date" name="date_from" /></label>
      <label>Through date (UTC)<input type="date" name="date_to" /></label>
      <label>Minimum price (₹)<input type="number" min="0" step=".01" name="min_price" /></label>
      <label>Maximum price (₹)<input type="number" min="0" step=".01" name="max_price" /></label>
    </div></details>
  </form>;
}

export function EventBoard({ token }: { token: string }) {
  const [query, setQuery] = useState("");
  const [revision, refresh] = useState(0);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const list = useList<TicketEvent>(query ? `events/search?${query}` : "events", token, revision);
  const now = useNow();
  async function book(event: TicketEvent, tickets: number) {
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await request<Booking>(`events/${event.id}/book`, token, { tickets });
      setNotice(`Booked ${tickets} ${tickets === 1 ? "ticket" : "tickets"} for ${event.name}. Total ${money(result.total_price)}.`);
    } catch (err) { setError((err as Error).message); }
    finally { refresh(n => n + 1); setBusy(false); }
  }
  return <main className="board"><h1>Upcoming events</h1>
    <Filters onApply={value => { setQuery(value); setNotice(""); setError(""); refresh(n => n + 1); }} />
    {notice && <p role="status">{notice}</p>}
    {(error || list.error) && <p role="alert">{error || list.error}</p>}
    {list.error && <button className="secondary" onClick={() => refresh(n => n + 1)}>Retry</button>}
    {!list.items && !list.error && <p aria-live="polite">Loading events…</p>}
    {list.items?.length === 0 && <p>No upcoming events match this search.</p>}
    <div className="tickets">{list.items?.map(event =>
      <EventCard key={event.id} event={event} now={now} busy={busy} onBook={n => book(event, n)} />)}</div>
  </main>;
}

export function MyBookings({ token }: { token: string }) {
  const [revision, refresh] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const list = useList<Booking>("bookings/me", token, revision);
  const now = useNow();
  async function cancel(booking: Booking) {
    setBusy(true); setError(""); setNotice("");
    try {
      await request(`bookings/${booking.id}/cancel`, token, {});
      setNotice(`Booking for ${booking.event_name} cancelled.`);
    } catch (err) { setError((err as Error).message); }
    finally { refresh(n => n + 1); setBusy(false); }
  }
  return <main className="board"><h1>My Bookings</h1>
    {notice && <p role="status">{notice}</p>}
    {(error || list.error) && <p role="alert">{error || list.error}</p>}
    {list.error && <button className="secondary" onClick={() => refresh(n => n + 1)}>Retry</button>}
    {!list.items && !list.error && <p aria-live="polite">Loading bookings…</p>}
    {list.items?.length === 0 && <p>Your bookings will appear here once you book an event.</p>}
    <div className="tickets">{list.items?.map(b => <article className="ticket" key={b.id}>
      <div className="ticket-main"><p className="category">{b.status}</p><h2>{b.event_name}</h2>
        <time dateTime={b.starts_at}>{dateTime(b.starts_at)}</time>
        <p className="muted">Booked {dateTime(b.booked_at)} · #{b.id}</p>
      </div>
      <div className="ticket-stub"><p>{b.tickets} × {money(b.unit_price)}</p>
        <strong>Total {money(b.total_price)}</strong>
        {b.status === "confirmed" && new Date(b.starts_at).getTime() > now &&
          <button className="secondary" disabled={busy} onClick={() => cancel(b)}>Cancel booking</button>}
      </div>
    </article>)}</div>
  </main>;
}
