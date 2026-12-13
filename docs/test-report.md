# Ticket Desk test report

**Revision tested:** `dd47ecd` (staff event dashboard). **Verification dates:** 12–13 December 2026.

| Check | Observed result |
| --- | --- |
| Django backend | 40 tests passed on Windows with Python 3.12. A fresh export of the tracked source passed using the project virtual environment. Django reported no system-check issues or missing migrations. |
| React components | 3 tests passed. The tests cover switching to registration, disabled purchase controls for sold-out or started events, and handling an expired login. |
| Production build | TypeScript and Vite succeeded. The public source and its npm lockfile were also installed, tested and built on Linux with Node 24. |
| Customer walkthrough | Passed in Chrome against the Django API and an isolated SQLite database. The scenario uses mobile and desktop viewport widths. |
| Staff walkthrough | Passed in Chrome using the same API. Tests cover staff controls, conflict messages and deletion confirmation. |

## Business rules exercised

- Two buyers requested the last seat on separate database connections. One received HTTP 201 and one received HTTP 409. The test checked the remaining seat count and the single booking record.
- A simulated failure while saving the booking rolled back the reservation. Changing an event price preserved the original purchase price and total.
- Two simultaneous cancellation requests restored the inventory once. Requests at or after the start time were rejected, and a different user could neither see nor cancel the booking.
- Event tests check permissions, duplicate codes, combined filters, date boundaries, inventory edits and protection for events with booking history.
- In the customer walkthrough, a buyer searched by venue, bought two tickets at ₹125.50, saw the sold-out state, cancelled the ₹251.00 purchase and saw two available seats again. The cancelled record remained visible after a new sign-in.
- In the staff walkthrough, an organiser corrected a duplicate code, created an event, edited the price, added four seats and deleted it after confirmation. Attempting to delete an event with booking history produced a conflict.

Run the [commands in the README](../README.md#tests) to reproduce the checks. Each browser run uses a temporary database. The pass counts describe the executed suites; code coverage was not measured.
