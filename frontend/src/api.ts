import { useEffect, useState } from "react";

export interface TicketEvent {
  id: number;
  code: string;
  name: string;
  venue: string;
  category: string;
  starts_at: string;
  ticket_price: string;
  available_seats: number;
}

export interface Booking {
  id: number;
  event_name: string;
  starts_at: string;
  booked_at: string;
  tickets: number;
  unit_price: string;
  total_price: string;
  status: "confirmed" | "cancelled";
}

export async function request<T>(path: string, token = "", body?: object, signal?: AbortSignal): Promise<T> {
  const headers = new Headers();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (body) headers.set("Content-Type", "application/json");
  const response = await fetch(`/api/${path}`, {
    method: body ? "POST" : "GET", headers, body: body && JSON.stringify(body), signal,
  });
  if (response.ok) return response.json();
  if (response.status === 401 && token && sessionStorage.getItem("ticket-access") === token) {
    window.dispatchEvent(new Event("ticket-session-expired"));
  }
  const errors = await response.json().catch(() => ({}));
  const message = Object.entries(errors)
    .filter(([key]) => key !== "code" && key !== "messages")
    .map(([key, value]) => key === "detail" ? String(value) : `${key}: ${value}`).join(" ");
  throw new Error(message || `Request failed (${response.status}). Please try again.`);
}

export function useList<T>(path: string, token: string, revision: number) {
  const [items, setItems] = useState<T[] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    setItems(null);
    setError("");
    request<T[]>(path, token, undefined, controller.signal)
      .then(data => { if (!controller.signal.aborted) setItems(data); })
      .catch(err => { if (!controller.signal.aborted) setError(String(err.message)); });
    return () => controller.abort();
  }, [path, token, revision]);
  return { items, error };
}

export function useNow() {
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);
  return now;
}

export const money = (amount: number | string) =>
  Number(amount).toLocaleString("en-IN", { style: "currency", currency: "INR" });
export const dateTime = (value: string) =>
  new Date(value).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" });
