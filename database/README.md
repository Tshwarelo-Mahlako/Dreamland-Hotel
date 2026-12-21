# Dreamland Database

This folder contains SQLite databases for the Dreamland project.

## Files

- `schema.sql` — SQL schema for the users database.
- `users.db` — SQLite database for registered users.
- `tickets_schema.sql` — SQL schema for the tickets database.
- `tickets_db.db` — SQLite database for booking/inquiry tickets.

## `users` table (`users.db`)

Stores registered user accounts.

| Column        | Type    | Notes                                      |
|---------------|---------|--------------------------------------------|
| id            | INTEGER | Primary key (auto-increment)               |
| full_name     | TEXT    | Required                                   |
| email         | TEXT    | Required, unique                           |
| phone         | TEXT    | Optional                                   |
| password_hash | TEXT    | Required (store a hash, never plain text)  |
| role          | TEXT    | `user` or `admin` (default: `user`)        |
| is_active     | INTEGER | `1` = active, `0` = disabled (default: 1)  |
| credit_balance_cents | INTEGER | My Credit balance in cents (new accounts start at 500000) |
| created_at    | TEXT    | Timestamp (UTC, set automatically)         |
| updated_at    | TEXT    | Timestamp (UTC, set automatically)         |

New registrations are created with `is_active = 0` and are activated only after the emailed five-character code is entered. Codes expire after 10 minutes and allow up to five attempts. The `email_verification_tokens` table stores a SHA-256 code hash and expiry, not the code itself.

My Credit is stored per account in integer cents. Paying for a hotel cart item checks the server-calculated booking total and deducts credit in the same database transaction that records the payment and removes the cart item. Accounts in an existing database receive the 500000-cent starting balance when the server migrates the schema. Resort, park, and accommodation bookings cannot be paid until their prices are configured. Voucher top-ups are not connected, so the displayed starting balance is for this local/demo app and is not redeemable cash.

Day-only and Night-only hotel bookings collect one date and are charged for one period. Night dates may start today; Day dates must start tomorrow. Selecting both Day and Night collects check-in and check-out dates, both starting no earlier than tomorrow, and uses the full-day price for the date range. Previously saved single-period bookings without dates remain payable using their original one-period price.

After a successful hotel payment, the server sends two booking confirmation emails to the buyer's account email using the configured SMTP settings. If email delivery fails, the payment remains successful and the cart reports that confirmation emails could not be sent.

## `tickets` table (`tickets_db.db`)

Stores booking and inquiry tickets (Hotel, Resort, Park, Accommodation).

| Column           | Type    | Notes                                                     |
|------------------|---------|-----------------------------------------------------------|
| id               | INTEGER | Primary key (auto-increment)                              |
| ticket_ref       | TEXT    | Required, unique reference (e.g. `TKT-2026-0001`)         |
| full_name        | TEXT    | Required                                                  |
| email            | TEXT    | Optional                                                  |
| phone            | TEXT    | Required                                                  |
| booking_type     | TEXT    | `hotel`, `resort`, `park`, or `accommodation`             |
| check_in_date    | TEXT    | Check-in / visit date (YYYY-MM-DD)                        |
| check_out_date   | TEXT    | Check-out date (YYYY-MM-DD, if applicable)                |
| guests           | TEXT    | Number of guests/visitors                                 |
| package_type     | TEXT    | Room/package/visit type                                   |
| special_requests | TEXT    | Optional notes                                            |
| status           | TEXT    | `pending`, `confirmed`, `cancelled`, `completed`          |
| user_id          | INTEGER | Optional reference to `users.id`                          |
| created_at       | TEXT    | Timestamp (UTC, set automatically)                        |
| updated_at       | TEXT    | Timestamp (UTC, set automatically)                        |

## Notes

- Passwords should be hashed before saving (for example using bcrypt/argon2 in your backend). Do not store plain-text passwords.
- Both databases are SQLite and can be used directly with Python, PHP (PDO SQLite), Node.js, etc.
- If you prefer MySQL/XAMPP, these schemas can be adapted.

## Registration email verification

The site includes a Python standard-library server in `server.py`. It serves the public HTML pages and the same-origin `/api/register` endpoint. Registration first sends a randomly generated five-character code containing uppercase letters and digits. The form retains the entered registration details and reveals a code field; the account is activated after the code is verified. The server reads settings from a project-root `.env` file (process environment variables take precedence); SMTP secrets must not be added to the HTML or committed to source control. `.env.example` provides a safe template.

Required settings:

- `SMTP_HOST` — SMTP server hostname.
- `SMTP_FROM` — sender address authorized by the provider; if omitted, `SMTP_USER` is used.

Optional settings:

- `SMTP_PORT` — defaults to `587` (STARTTLS).
- `SMTP_USER` and `SMTP_PASS` — authentication names used by `.env`; `SMTP_USERNAME` and `SMTP_PASSWORD` are also accepted. Both must be set together when the server requires authentication.
- `SMTP_USE_SSL` — set to `true` for implicit TLS, commonly port `465`.
- `HOST` and `PORT` — server bind address and port; defaults to `127.0.0.1:8000`.

For Gmail, use an app password (not your regular account password). Set `SMTP_USER` to the Gmail account and `SMTP_PASS` to its app password in `.env`. For other providers, use their SMTP host and credentials. Do not copy example credentials into `.env`.

On Windows PowerShell, start the app from the project folder:

```powershell
python server.py
```

The current `.env` configures Gmail SMTP with STARTTLS. Configure `HOST` and `PORT` for deployment. The in-memory code-request rate limit is intended as a basic safeguard; use a reverse-proxy or provider-side rate limit for a public production service.
