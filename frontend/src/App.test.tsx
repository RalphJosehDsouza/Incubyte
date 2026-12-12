import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { App } from "./App";

afterEach(() => {
  cleanup();
  sessionStorage.clear();
  vi.unstubAllGlobals();
});

const event = {
  id: 7, code: "JAZZ", name: "Jazz Night", venue: "Bandra Hall", category: "concert",
  starts_at: new Date(Date.now() + 86400000).toISOString(), ticket_price: "125.50", available_seats: 2,
};

it("opens sign-in and lets a visitor switch to registration", () => {
  render(<App />);
  expect(screen.getByRole("heading", { name: "Sign in" })).toBeTruthy();
  fireEvent.click(screen.getByRole("button", { name: "Create an account" }));
  expect(screen.getByRole("heading", { name: "Create an account" })).toBeTruthy();
});

it("disables buying for sold-out and started events", async () => {
  sessionStorage.setItem("ticket-access", "test-token");
  vi.stubGlobal("fetch", vi.fn(async () => Response.json([
    { ...event, available_seats: 0 },
    { ...event, id: 8, name: "Earlier show", starts_at: new Date(0).toISOString() },
  ])));
  render(<App />);
  for (const name of ["Sold out", "Event started"]) {
    const button = await screen.findByRole<HTMLButtonElement>("button", { name });
    expect(button.disabled).toBe(true);
  }
});

it("returns to sign-in when the API rejects a stored token", async () => {
  sessionStorage.setItem("ticket-access", "expired");
  vi.stubGlobal("fetch", vi.fn(async () => Response.json({ detail: "Expired" }, { status: 401 })));
  render(<App />);
  await screen.findByRole("heading", { name: "Sign in" });
  await waitFor(() => expect(sessionStorage.getItem("ticket-access")).toBeNull());
  expect(screen.getByRole("alert").textContent).toContain("session");
});
