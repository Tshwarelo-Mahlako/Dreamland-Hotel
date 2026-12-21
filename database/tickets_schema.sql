-- Dreamland tickets database schema
-- Stores booking/inquiry tickets.

CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_ref TEXT NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    email TEXT,
    phone TEXT NOT NULL,
    booking_type TEXT NOT NULL CHECK (booking_type IN ('hotel', 'resort', 'park', 'accommodation')),
    check_in_date TEXT,
    check_out_date TEXT,
    guests TEXT,
    package_type TEXT,
    special_requests TEXT,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'confirmed', 'cancelled', 'completed')),
    user_id INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_tickets_ticket_ref ON tickets (ticket_ref);
CREATE INDEX IF NOT EXISTS idx_tickets_booking_type ON tickets (booking_type);
CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets (status);
CREATE INDEX IF NOT EXISTS idx_tickets_created_at ON tickets (created_at);
