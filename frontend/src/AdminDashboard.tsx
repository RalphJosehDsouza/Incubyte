import { useState, type FormEvent } from "react";
import { dateTime, money, request, useList, type TicketEvent } from "./api";

type Action = { kind: "create" } | { kind: "edit" | "seats" | "delete"; event: TicketEvent };

function localStart(value: string) {
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

export function AdminDashboard({ token }: { token: string }) {
  const [action, setAction] = useState<Action | null>(null);
  const [revision, refresh] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const list = useList<TicketEvent>("events?scope=all", token, revision);
  const selected = action && "event" in action ? action.event : undefined;

  function open(value: Action | null) {
    setAction(value); setError(""); setNotice("");
  }

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!action || busy) return;
    const data = new FormData(e.currentTarget);
    const field = (name: string) => String(data.get(name) ?? "").trim();
    setBusy(true); setError("");
    try {
      let message: string;
      if (action.kind === "delete") {
        await request(`events/${action.event.id}`, token, undefined, undefined, "DELETE");
        message = `Deleted ${action.event.name}.`;
      } else if (action.kind === "seats") {
        const event = await request<TicketEvent>(`events/${action.event.id}/add-seats`, token, { seats: Number(field("seats")) });
        message = `${event.name} now has ${event.available_seats} seats available.`;
      } else {
        const start = field("starts_at");
        // Retain exact seconds and timezone on edits that only change other fields.
        const starts_at = selected && start === localStart(selected.starts_at)
          ? selected.starts_at : new Date(start).toISOString();
        const details = { code: field("code"), name: field("name"), venue: field("venue"),
          category: field("category"), ticket_price: field("ticket_price"), starts_at };
        const result = action.kind === "create"
          ? await request<TicketEvent>("events", token, { ...details, available_seats: Number(field("seats")) })
          : await request<TicketEvent>(`events/${action.event.id}`, token, details, undefined, "PUT");
        message = `${action.kind === "create" ? "Created" : "Updated"} ${result.name}.`;
      }
      setAction(null); setNotice(message); refresh(n => n + 1);
    } catch (err) { setError((err as Error).message); }
    finally { setBusy(false); }
  }

  return <main className="board"><h1>Manage events</h1>
    {!action && <button onClick={() => open({ kind: "create" })}>Create event</button>}
    {notice && <p role="status">{notice}</p>}
    {action && <form className="filters admin-editor" onSubmit={submit}>
      <h2>{action.kind === "create" ? "New event" : action.kind === "edit" ? "Edit event"
        : action.kind === "seats" ? `Add seats to ${selected?.name}` : `Delete ${selected?.name}?`}</h2>
      {action.kind === "delete" ? <p>This removes the event from the catalogue.</p>
        : action.kind === "seats" ? <label>Seats to add<input name="seats" type="number" min="1" step="1" required /></label>
        : <div className="filter-grid">
          <label>Event code<input name="code" maxLength={64} defaultValue={selected?.code} required /></label>
          <label>Event name<input name="name" defaultValue={selected?.name} maxLength={200} required /></label>
          <label>Venue<input name="venue" defaultValue={selected?.venue} maxLength={200} required /></label>
          <label>Category<input name="category" defaultValue={selected?.category} maxLength={80} required /></label>
          <label>Start (local time)<input name="starts_at" type="datetime-local"
            defaultValue={selected ? localStart(selected.starts_at) : ""} required /></label>
          <label>Ticket price (₹)<input name="ticket_price" type="number" min="0" step=".01"
            defaultValue={selected?.ticket_price} required /></label>
          {action.kind === "create" && <label>Initial seats<input name="seats" type="number" min="0" step="1" required /></label>}
        </div>}
      {error && <p role="alert">{error}</p>}
      <div className="filter-row"><button disabled={busy}>{action.kind === "delete" ? "Confirm deletion"
        : action.kind === "seats" ? "Add seats" : "Save event"}</button>
        <button type="button" className="secondary" disabled={busy} onClick={() => open(null)}>Cancel</button></div>
    </form>}
    {list.error && <p role="alert">{list.error} <button onClick={() => refresh(n => n + 1)}>Retry</button></p>}
    {!list.items && !list.error && <p aria-live="polite">Loading inventory…</p>}
    {list.items?.length === 0 && <p>No events yet.</p>}
    <div className="tickets">{list.items?.map(event => <article className="ticket" key={event.id}>
      <div className="ticket-main"><p className="category">{event.category} · {event.code}</p>
        <h2>{event.name}</h2><p>{event.venue} · {dateTime(event.starts_at)}</p>
        <p>{money(event.ticket_price)} · {event.available_seats} seats available</p></div>
      <div className="ticket-stub">{(["edit", "seats", "delete"] as const).map(kind =>
        <button key={kind} className="secondary" disabled={!!action} onClick={() => {
          open({ kind, event }); window.scrollTo(0, 0);
        }}>{kind === "edit" ? "Edit" : kind === "seats" ? "Add seats" : "Delete"}</button>)}</div>
    </article>)}</div>
  </main>;
}
