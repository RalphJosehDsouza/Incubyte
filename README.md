# Ticket Desk

Ticket Desk lets customers find events, reserve tickets, view their purchases and cancel before an event starts. Staff manage the event catalogue and inventory. The React and TypeScript interface uses Vite and Tailwind. The Django REST API uses JWT authentication and a file-backed SQLite database.

## Run locally on Windows

Use Python 3.12, Node.js with npm, and two Command Prompt windows. Google Chrome is needed for the automated browser walkthrough.

In the first window, clone the project, create the database and choose credentials for a local staff account:

```cmd
git clone https://github.com/RalphJosehDsouza/Incubyte.git
cd Incubyte
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.venv\Scripts\python.exe backend\manage.py migrate
.venv\Scripts\python.exe backend\manage.py createsuperuser
.venv\Scripts\python.exe backend\manage.py runserver 127.0.0.1:8000
```

In the second window, start from the repository root:

```cmd
cd frontend
npm ci
npm run dev
```

Open the local URL printed by Vite, normally http://localhost:5173. Keep both terminals running. Vite forwards API requests to Django on port 8000. Development data persists in `backend/db.sqlite3`. The default settings are for local development.

## Try a booking

1. Sign in with the staff account and open **Manage events**. Create a future event with two seats at ₹125.50 each. A fresh database starts with an empty catalogue.
2. Sign out, choose **Create an account**, and register a customer. Search by venue, choose two tickets and book. The event now shows **Sold out**.
3. Open **My Bookings**. The original total is ₹251.00. Cancel before the event starts, return to **Events**, and check that both seats are available again.
4. As staff, change the price or add seats. The recorded purchase keeps its original total. Deleting or rescheduling an event with booking history returns a conflict, including when its bookings have been cancelled.

## Screenshots

| Customer event board | Confirmed purchase |
| --- | --- |
| ![Mobile event board showing future events and seat availability](docs/screenshots/events.png) | ![My Bookings showing a confirmed two-ticket purchase](docs/screenshots/bookings.png) |

![Staff inventory showing event details and controls for editing, adding seats and deleting](docs/screenshots/admin.png)

## Implementation

- The API derives the buyer from the authenticated request. Staff permissions are checked on the server for inventory and catalogue changes.
- The database stores prices in integer paise. A booking records the unit price and total at purchase.
- Reservation and cancellation each run inside a database transaction. A failed booking insert rolls back the seat reservation. A conditional status update prevents a second cancellation from restoring the same tickets again.
- Search combines name, venue, category, UTC date range and price range. Date and price bounds are inclusive. Listings include sold-out future events and use event ID to break ties in start time.

## Tests

From the repository root:

```cmd
pushd backend
..\.venv\Scripts\python.exe manage.py test ticketing
popd
pushd frontend
npm test
npm run build
popd
.venv\Scripts\python.exe frontend\e2e\run.py
```

The browser runner serves the production build against a temporary database. It creates its own customers, staff and events. See the [test report](docs/test-report.md) for observed results and scope.

## My AI Usage

[Read the assessment conversation](prompts/README.md).

I used ChatGPT (Codex) to plan the API and test cases, draft Django and React changes, diagnose failing tests and exercise both workflows in Chrome. I reviewed the changes and ran the Git commits and pushes myself.

AI assistance was most useful when a test captured a specific business rule. For example, an exact duplicate event code originally returned HTTP 400, while a lowercase variant with surrounding spaces could create a second event. Tests for both inputs guided normalization and verified that each duplicate returns HTTP 409 and preserves the original record. For the last seat, a concurrency test checked what actually happened in the database after two buyers requested it.

I also learned to check generated Git commands. The assessment's example AI email attributed commits to an unrelated GitHub account. I corrected that attribution and retained AI-use descriptions in commit bodies. This history omits the co-author trailers requested in the assessment.
