# Incubyte event ticket booking kata

**Deadline:** Sunday, 13 December 2026 at 10:00 PM IST. Target a submission-ready repository by 8:00 PM IST. The two-hour buffer is for a clean checkout, evidence review and submission.

## 1. Architecture and repository

Use Django, Django REST Framework, Simple JWT and a file-backed SQLite database. Django supplies password hashing, database migrations and a trusted admin flag. SQLite keeps local setup small and supports atomic conditional writes. Use React, TypeScript, Vite, semantic HTML5, Tailwind and CSS3 for the SPA. Use Django tests for the API, Vitest and React Testing Library for components, and Playwright for one browser journey against the real API. Pin tested dependency versions and commit migrations and the frontend lockfile.

| Location | Responsibility |
| --- | --- |
| backend/config/ | Django settings, JWT configuration and root API routes |
| backend/ticketing/ | Models, migrations, serializers, routes, permissions, booking and cancellation transactions |
| backend/ticketing/tests/ | Auth, event management, search, booking, cancellation and concurrency tests |
| frontend/src/ | Auth, event discovery, my bookings and admin pages, shared form components and one API client |
| frontend/e2e/ | Browser journey using real accounts and a temporary database |
| docs/screenshots/ and docs/test-report.md | Final application screenshots and reproducible, dated test results |
| prompts/ | Original assessment-related AI sessions or public share links |
| README.md | Product overview, setup, admin creation, usage, test commands, screenshots and My AI Usage |

## 2. Data and invariants

- **User.** Use Django's user model with unique username and hashed password. Registration creates an ordinary user. Provision staff through a local management command such as Django's createsuperuser. Reject a registration attempt supplying admin privileges. Protect all event and booking endpoints, including browsing and search.
- **Event.** Store ID, unique event code, name, venue, category, timezone-aware start, ticket price and available seats. Normalize codes with trim and uppercase before inserts and updates. Enforce uniqueness in the database, and map collisions to a clear 409 response. Store money as integer minor units with a single documented currency (proposed INR). Accept exact decimal prices at the API boundary and reject excess precision. Price and seats may be zero. Reject negative amounts, blank required fields and noninteger seat counts.
- **Booking.** Store ID, user, event, positive ticket count, unit price at purchase, total paid, booking timestamp and confirmed/cancelled status. Compute price and user on the server. A price change must preserve the original booking total. Retain cancelled records in history.
- **Inventory.** Create accepts starting inventory. Subsequent inventory changes go through book, cancel and add-seats. Reject attempts to overwrite availability through event detail updates. Protect events with any booking history from deletion (409). Document this choice and test successful deletion of an unbooked event.
- **Clock.** Compare timezone-aware instants on the server. Upcoming, bookable and cancellable all use start strictly later than now. Equality means started. Display times locally and test both sides of the boundary with a controlled clock.

## 3. API contract and acceptance tests

Use 201 for creation, 200 for successful reads or updates, 204 for deletion, 400 for malformed values or filters, 401 for missing/invalid authentication, 403 for ordinary users attempting admin actions and 404 for an unknown resource. Use 409 for state conflicts. Return readable field or domain errors. Check rejected writes leave the stored state unchanged.

| Endpoint | Essential proof |
| --- | --- |
| POST /api/auth/register | Valid signup, duplicate username, password validation, privilege injection |
| POST /api/auth/login | Valid credentials yield a usable bearer token. Invalid credentials fail. Protected routes reject expired tokens |
| POST /api/events | Admin creates every required field. Duplicate normalized code, malformed date, invalid price or inventory fail |
| GET /api/events | Authenticated users see upcoming events ordered by start then ID. Exclude events at or before now. Include sold-out future events |
| GET /api/events/search | Case-insensitive name and venue substring, category match, inclusive date and price ranges. Combine filters with AND. Cover open-ended ranges, exact boundaries, reversed ranges, zero price and empty results. Define date-only filters in UTC and include the whole end date |
| PUT /api/events/:id | Edit metadata and price. Reject another event's code. Keeping the same code succeeds. Disallow moving a booked event to a different start time to preserve its cancellation deadline |
| DELETE /api/events/:id | Admin deletes unbooked event. Unknown event returns 404. Protect booking history |
| POST /api/events/:id/book | Accept a positive JSON integer, including the exact remaining quantity. Reject missing, null, boolean, string, zero, fractional, negative, over-capacity and started-event requests. Assert booking fields, totals and remaining seats |
| POST /api/events/:id/add-seats | Staff can add a positive integer, including to a sold-out event. Reject invalid quantities. Use a database increment to prevent lost updates |
| GET /api/bookings/me | User sees only their records, including cancelled bookings and original totals. Empty history returns an empty list |
| POST /api/bookings/:id/cancel | Owner cancels a confirmed future booking once. Restore exactly the booked quantity. Repeat and late attempts fail. Look up by owner and ID so a stranger receives 404, including a staff user acting on someone else's booking |

### Transaction tests that matter

1. Booking and cancellation each run in one transaction. A booking must reserve inventory with a conditional database write checking event ID, start and sufficient seats, then record the price from the same transaction. If creating the booking fails, the decrement rolls back.
2. Cancellation performs a conditional confirmed-to-cancelled update for that owner and a future event, then increments seats in the same transaction. If either write fails, both roll back.
3. Exercise real contention using a temporary file-backed SQLite database, distinct connections and synchronized starts. Make the first transactional operation acquire the write lock (or configure immediate write transactions and a bounded busy timeout). Two buyers racing for the last seat must produce one booking and one clear conflict. Two simultaneous cancellations must restore tickets once. Adding seats during a booking must preserve both successful changes. An unhandled database-lock error fails the test.

## 4. SPA and walkthrough

Design a compact event board with date, category, venue, price and remaining seats on each card. Put the ticket selector beside the Book button and show the total before confirmation. On mobile, stack filters above the list. Use labels, keyboard-accessible forms, visible focus, loading states and actionable inline errors.

| Screen | Completion check |
| --- | --- |
| Register / Login | Show field errors, sign in and reach the dashboard. Attach bearer token on protected calls. On expiry, return to login with a message |
| Upcoming events | Combine and clear filters. Show empty and error states. Disable Book for sold-out, started and pending requests. Refresh availability after booking or conflict. Re-evaluate the start time while the screen is open |
| My Bookings | Display event, quantity, original total, timestamp and status. Offer Cancel only while eligible. Refresh status and inventory after cancellation |
| Admin | Create, edit, delete with confirmation and add seats. Surface duplicate-code and protected-deletion errors. Gate controls by role and enforce permissions again on the server |

**End-to-end demonstration:** Admin creates a two-seat event. A user finds it by venue and books both seats. The board shows sold out. Admin changes the price. The user's original total remains visible. The user cancels, both seats return, and the event can be booked again. A second account sees an empty booking history.

## 5. Commit sequence and ownership

Ralph stages, commits and pushes manually. At each checkpoint the assistant supplies the changed paths, exact test command, observed result, suggested staging command and commit message. Pause after each red checkpoint so Ralph can review and commit the failing test before implementation starts. Pause again after green. A red test must fail for the intended missing behavior. Commit a refactor when there is a real simplification and rerun the tests. Split a row into smaller cycles when it contains independent behaviors.

| Order | First checkpoint (test) | Next checkpoint (implementation) |
| --- | --- | --- |
| 0 | Review this plan and verify remote history is fresh | docs: plan the event ticket booking kata |
| 1 | Bootstrap both projects and verify test runners | chore: scaffold Django API and React application |
| 2 | test(auth): specify registration and protected access | feat(auth): register users and issue JWTs |
| 3 | test(events): specify admin event creation and code uniqueness | feat(events): create events with validated inventory |
| 4 | test(events): cover upcoming listings and combined search | feat(events): list and filter upcoming events |
| 5 | test(events): cover event edits, deletion and seat additions | feat(events): manage event details and stock |
| 6 | test(bookings): cover ticket limits and purchase totals | feat(bookings): reserve seats and record the purchase |
| 7 | test(bookings): cover owner history and cancellation | feat(bookings): restore seats once on eligible cancellation |
| 8 | test(bookings): exercise concurrent writes and rollback | fix or refactor only if these tests identify a change |
| 9 | test(ui): cover sign-in, discovery and booking controls | feat(ui): build event discovery and booking |
| 10 | test(ui): cover booking history and admin actions | feat(ui): add booking history and event management |
| 11 | test(e2e): verify the purchase and cancellation journey | Fix observed integration issues in focused commits |
| 12 | Verify final test evidence, screenshots, full prompt history and clean setup | docs: document setup, test results and AI usage |

Build race and rollback tests during the relevant behavior cycles wherever practical. Record an already-passing regression test honestly. Never recreate failing history after implementation.

**AI attribution:** Every AI-assisted commit, including planning, tests, debugging and documentation, needs a truthful description of the assistance and the co-author trailer. In the Git commit editor, leave two empty lines before the trailer as the brief requests. Example for the first commit:

    docs: plan the event ticket booking kata

    Used ChatGPT (Codex) to map assessment requirements to API behavior,
    test cases and commit checkpoints.


    Co-authored-by: ChatGPT <AI@users.noreply.github.com>

The email follows the assessment's example convention. Keep the Git author as Ralph. Under the exact README heading **My AI Usage**, identify each tool, describe actual contributions and give a personal reflection with a concrete decision or correction.

## 6. Schedule and submission

| Target (IST) | Exit condition |
| --- | --- |
| Sat 12 Dec | Resolve remote freshness, commit plan, bootstrap, complete backend TDD through booking and cancellation. Preserve the AI sessions as work progresses |
| Sun 13 Dec by 2 PM | Finish contention tests and the four usable SPA screens |
| By 5 PM | Run browser journey, responsive checks, backend/frontend tests, coverage and production frontend build. Fix observed failures |
| By 8 PM | Reproduce setup from a clean checkout, capture screenshots, record actual test results and complete README and prompts |
| Before 10 PM | Ralph verifies the final public repository and submits its URL through the emailed form. Deployment is optional and comes after mandatory deliverables |

**Final evidence checklist**

- Verify remote branches and history before the first commit. Use a fresh repository whose first commit postdates receipt of the assessment on 10 December at 7:52 PM IST. Preserve original work and genuine commit dates.
- README documents prerequisites, installation, environment configuration, migrations, ordinary user registration, admin creation, both start commands and test commands. Include an example environment file and keep real credentials and local database files out of Git.
- Capture real screenshots of discovery, booking history and admin management. Test report records commands, environment, pass/fail/skip counts, coverage with scope, concurrency results, browser journey and build outcome.
- Put every AI assessment session, including this planning conversation, under root prompts/ as an original export or public share link. When export/storage is unavailable, copy each session in full and name the tool. Preserve content and format. Only redact credentials, personal information and local paths. Refresh history through the final AI-assisted work.
- Inspect the final commit history and co-author trailers. Open the public repository signed out and verify the submitted revision contains the working app, screenshots, report and prompts.
- Private submission alternative in the brief: commit all work, run `git bundle create Ralph-Joseph-Dsouza.bundle --all`, then `git bundle verify Ralph-Joseph-Dsouza.bundle`. Use the assessment's bundle upload route and complete the emailed submission form.
