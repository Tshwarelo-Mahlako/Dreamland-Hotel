import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import smtplib
import sqlite3
import ssl
import time
from contextlib import closing
from datetime import date, timedelta
from decimal import Decimal
from email.message import EmailMessage
from html import escape as escape_html
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parent


def load_dotenv(path):
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            os.environ.setdefault(key, value)


load_dotenv(ROOT / ".env")
DATABASE_PATH = Path(os.environ.get("DREAMLAND_USERS_DB", ROOT / "database" / "users.db"))
TICKETS_DATABASE_PATH = Path(os.environ.get("DREAMLAND_TICKETS_DB", ROOT / "database" / "tickets_db.db"))
CODE_LIFETIME_SECONDS = 10 * 60
SESSION_LIFETIME_SECONDS = 7 * 24 * 60 * 60
MAX_CODE_ATTEMPTS = 5
VERIFICATION_CODE_CHARACTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
MAX_REQUEST_BYTES = 16 * 1024
REGISTRATION_RATE_WINDOW = 15 * 60
MAX_REGISTRATIONS_PER_IP = 5
_rate_lock = Lock()
_registration_requests = {}
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


class RegistrationError(Exception):
    pass


class EmailConfigurationError(Exception):
    pass


class SignInError(Exception):
    pass


class CartError(Exception):
    pass


class InsufficientCreditError(Exception):
    pass


class CartItemNotFoundError(Exception):
    pass


class BookingNotFoundError(Exception):
    pass


class AdminError(Exception):
    pass


class UserNotFoundError(Exception):
    pass


class TicketNotFoundError(Exception):
    pass


CART_FIELDS = {
    "hotel": {
        "required": (
            "hotelName", "hotelPhone", "hotelGuests", "hotelPeriod", "hotelRoom",
        ),
        "optional": ("hotelCheckIn", "hotelCheckOut", "hotelDate", "hotelNotes"),
    },
    "resort": {
        "required": ("resortName", "resortPhone", "resortCheckIn", "resortCheckOut", "resortGuests", "resortPackage"),
        "optional": ("resortNotes",),
    },
    "park": {
        "required": ("parkName", "parkPhone", "parkVisitDate", "parkVisitors", "parkPackage"),
        "optional": ("parkNotes",),
    },
    "accommodation": {
        "required": ("accomName", "accomPhone", "accomGuests", "accomType"),
        "optional": ("accomPeriod", "accomCheckIn", "accomCheckOut", "accomNotes"),
    },
}
HOTEL_RATES_ZAR = {
    "standard": 650,
    "deluxe": 900,
    "family": 1350,
    "suite": 1200,
}
HOTEL_PERIODS = {"day", "night", "full-day"}
BOOKING_PRICING_CONFIG = {
    "resort": {
        "option_field": "resortPackage",
        "option_rates": {"day-tour": 450, "overnight": 1100, "event": 2500, "other": 750},
        "option_labels": {
            "day-tour": "Day Tour",
            "overnight": "Overnight Stay",
            "event": "Event / Gathering",
            "other": "Other",
        },
        "group_field": "resortGuests",
        "group_multipliers": {"1-2": 1, "3-5": 2, "6-10": 3, "11+": 4},
        "check_in_field": "resortCheckIn",
        "check_out_field": "resortCheckOut",
        "unit": "day",
        "price_total_key": "resortPriceTotal",
        "duration_key": "resortPriceDuration",
        "name_field": "resortName",
        "option_title": "Package",
        "guests_title": "Guests",
        "subject": "Elsima Resort Booking Confirmation",
        "heading": "Welcome to Elsima Resort",
        "intro": "Your resort booking is confirmed.",
    },
    "park": {
        "option_field": "parkPackage",
        "option_rates": {"day-pass": 250, "picnic": 600, "event": 1500, "other": 400},
        "option_labels": {
            "day-pass": "Day Pass",
            "picnic": "Picnic / Gathering",
            "event": "Event",
            "other": "Other",
        },
        "group_field": "parkVisitors",
        "group_multipliers": {"1-5": 1, "6-15": 2, "16-30": 3, "31+": 4},
        "check_in_field": None,
        "check_out_field": None,
        "unit": "visit",
        "price_total_key": "parkPriceTotal",
        "duration_key": "parkPriceDuration",
        "name_field": "parkName",
        "option_title": "Visit Type",
        "guests_title": "Visitors",
        "subject": "Elsima Park Visit Confirmation",
        "heading": "Welcome to Elsima Park",
        "intro": "Your park visit booking is confirmed.",
    },
    "accommodation": {
        "option_field": "accomType",
        "option_rates": {"room": 650, "cottage": 1200, "villa": 2200, "other": 850},
        "option_labels": {
            "room": "Room",
            "cottage": "Cottage",
            "villa": "Villa",
            "other": "Other",
        },
        "group_field": "accomGuests",
        "group_multipliers": {"1-2": 1, "3-4": 2, "5-8": 3, "9+": 4},
        "check_in_field": None,
        "check_out_field": None,
        "period_field": "accomPeriod",
        "period_rates": {
            "1-day": 550,
            "weekend": 1250,
            "weekdays": 1800,
            "week": 2000,
            "2-weeks": 3500,
            "1-month": 5000,
            "3-month": 12000,
            "6-month": 30000,
            "1-year": 50000,
        },
        "period_labels": {
            "1-day": "1 Day",
            "weekend": "1 Weekend",
            "weekdays": "1 Weekdays (Mon-Fri)",
            "week": "1 Week",
            "2-weeks": "2 Weeks",
            "1-month": "1 Month",
            "3-month": "3 Months",
            "6-month": "6 Months",
            "1-year": "1 Year",
        },
        "unit": "night",
        "price_total_key": "accomPriceTotal",
        "duration_key": "accomPriceDuration",
        "name_field": "accomName",
        "option_title": "Accommodation Type",
        "guests_title": "Guests",
        "subject": "Elsima Accommodation Booking Confirmation",
        "heading": "Welcome to Elsima Accommodation",
        "intro": "Your accommodation booking is confirmed.",
    },
}
BOOKING_REFERENCE_PREFIXES = {
    "hotel": "H",
    "park": "P",
    "resort": "R",
    "accommodation": "A",
}
BOOKING_REFERENCE_CHARACTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def format_zar(amount):
    return "ZAR " + "{:,.2f}".format(amount).replace(",", " ").replace(".", ",")


def generate_booking_reference(booking_type):
    prefix = BOOKING_REFERENCE_PREFIXES[booking_type]
    suffix = "".join(secrets.choice(BOOKING_REFERENCE_CHARACTERS) for _ in range(9))
    return prefix + suffix


def connect_database():
    connection = sqlite3.connect(DATABASE_PATH, timeout=10)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def connect_tickets_database():
    connection = sqlite3.connect(TICKETS_DATABASE_PATH, timeout=10)
    return connection


def initialize_tickets_database():
    TICKETS_DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    schema_path = ROOT / "database" / "tickets_schema.sql"
    with closing(connect_tickets_database()) as connection:
        connection.executescript(schema_path.read_text(encoding="utf-8-sig"))
        connection.commit()


def initialize_database():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    schema_path = ROOT / "database" / "schema.sql"
    with closing(connect_database()) as connection:
        connection.executescript(schema_path.read_text(encoding="utf-8-sig"))
        user_columns = {
            row[1] for row in connection.execute("PRAGMA table_info(users)")
        }
        if "credit_balance_cents" not in user_columns:
            connection.execute(
                "ALTER TABLE users ADD COLUMN credit_balance_cents "
                "INTEGER NOT NULL DEFAULT 500000 CHECK (credit_balance_cents >= 0)"
            )
        columns = {
            row[1] for row in connection.execute("PRAGMA table_info(email_verification_tokens)")
        }
        if "attempts" not in columns:
            connection.execute(
                "ALTER TABLE email_verification_tokens "
                "ADD COLUMN attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0)"
            )
            connection.execute("DELETE FROM email_verification_tokens")
        connection.commit()


def validate_cart_item(data, allow_legacy_single_period_without_date=False):
    if not isinstance(data, dict):
        raise CartError("Submit a valid booking.")
    booking_type = data.get("bookingType")
    if booking_type not in CART_FIELDS:
        raise CartError("Choose a valid booking type.")
    fields = CART_FIELDS[booking_type]
    supplied_details = data.get("details")
    if not isinstance(supplied_details, dict):
        raise CartError("Submit valid booking details.")

    details = {}
    for field in fields["required"] + fields["optional"]:
        value = supplied_details.get(field, "")
        if not isinstance(value, str):
            raise CartError("Booking details must be text.")
        value = value.strip()
        limit = 500 if field.endswith("Notes") else 160
        if len(value) > limit:
            raise CartError("One or more booking details are too long.")
        if field in fields["required"] and not value:
            raise CartError("Complete all required booking details.")
        if value:
            details[field] = value

    if booking_type == "hotel":
        if details["hotelRoom"] not in HOTEL_RATES_ZAR:
            raise CartError("Choose a valid hotel room type.")
        if not re.fullmatch(r"\d+", details["hotelGuests"]) or int(details["hotelGuests"]) < 1:
            raise CartError("Enter a valid number of hotel guests.")
        if details["hotelPeriod"] not in HOTEL_PERIODS:
            raise CartError("Choose Day, Night, or Full day.")
        if details["hotelPeriod"] == "full-day":
            date_fields = ["hotelCheckIn", "hotelCheckOut"]
            if any(not details.get(field) for field in date_fields):
                raise CartError("Enter check-in and check-out dates for this hotel booking.")
            details.pop("hotelDate", None)
        elif details["hotelPeriod"] in ("day", "night"):
            if details.get("hotelDate"):
                details.pop("hotelCheckIn", None)
                details.pop("hotelCheckOut", None)
                date_fields = ["hotelDate"]
            elif allow_legacy_single_period_without_date:
                has_check_in = bool(details.get("hotelCheckIn"))
                has_check_out = bool(details.get("hotelCheckOut"))
                if details["hotelPeriod"] == "night" and has_check_in != has_check_out:
                    raise CartError("Enter both check-in and check-out dates.")
                date_fields = (
                    ["hotelCheckIn", "hotelCheckOut"]
                    if details["hotelPeriod"] == "night" and has_check_in
                    else []
                )
            else:
                raise CartError("Enter a date for this Day or Night booking.")
        else:
            details.pop("hotelCheckIn", None)
            details.pop("hotelCheckOut", None)
            details.pop("hotelDate", None)
            date_fields = []
    else:
        cfg = BOOKING_PRICING_CONFIG[booking_type]
        if details[cfg["option_field"]] not in cfg["option_rates"]:
            raise CartError("Choose a valid {} option.".format(booking_type))
        if details[cfg["group_field"]] not in cfg["group_multipliers"]:
            raise CartError("Choose a valid number of guests.")
        if booking_type == "accommodation":
            period_field = cfg["period_field"]
            if details.get(period_field):
                if details[period_field] not in cfg["period_rates"]:
                    raise CartError("Choose a valid stay period.")
                details.pop("accomCheckIn", None)
                details.pop("accomCheckOut", None)
                date_fields = []
            elif allow_legacy_single_period_without_date and details.get("accomCheckIn") and details.get("accomCheckOut"):
                date_fields = ["accomCheckIn", "accomCheckOut"]
            else:
                raise CartError("Choose the period that you will stay.")
        else:
            date_fields = [
                field for field in fields["required"]
                if field.endswith("CheckIn") or field.endswith("CheckOut") or field.endswith("VisitDate")
            ]
    for field in date_fields:
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", details[field]):
                raise ValueError
            date.fromisoformat(details[field])
        except ValueError as exc:
            raise CartError("Enter valid booking dates.") from exc

    if booking_type == "hotel" and date_fields:
        minimum_date = date.today()
        if details["hotelPeriod"] != "night":
            minimum_date += timedelta(days=1)
        if any(date.fromisoformat(details[field]) < minimum_date for field in date_fields):
            raise CartError(
                "Choose a booking date on or after {}.".format(minimum_date.isoformat())
            )
    elif booking_type != "hotel" and date_fields and not allow_legacy_single_period_without_date:
        minimum_date = date.today()
        if any(date.fromisoformat(details[field]) < minimum_date for field in date_fields):
            raise CartError(
                "Choose a booking date on or after {}.".format(minimum_date.isoformat())
            )

    if booking_type not in ("park", "accommodation") and (
        booking_type != "hotel" or details.get("hotelCheckIn")
    ) or (booking_type == "accommodation" and details.get("accomCheckIn")):
        date_prefix = {"hotel": "hotel", "resort": "resort", "accommodation": "accom"}[booking_type]
        check_in = details[date_prefix + "CheckIn"]
        check_out = details[date_prefix + "CheckOut"]
        if check_out < check_in:
            raise CartError("Check-out date must be on or after check-in.")
    return booking_type, details


def _calculate_hotel_price_components(details):
    base_rate = Decimal(HOTEL_RATES_ZAR[details["hotelRoom"]])
    guests = int(details["hotelGuests"])
    period = details["hotelPeriod"]
    if period in ("full-day", "night") and details.get("hotelCheckIn") and details.get("hotelCheckOut"):
        check_in = date.fromisoformat(details["hotelCheckIn"])
        check_out = date.fromisoformat(details["hotelCheckOut"])
        periods = max(1, (check_out - check_in).days)
    else:
        periods = 1
    discount = 0 if guests == 1 else 20 if guests == 2 else 30 if guests <= 4 else 45
    if period == "full-day":
        rate = base_rate * Decimal("1.5")
        unit = "per person/full day"
        duration_unit = "full day"
    else:
        rate = base_rate
        unit = "per person/12-hour {}".format(period)
        duration_unit = period
    total = rate * guests * periods * Decimal(100 - discount) / Decimal(100)
    total = total.quantize(Decimal("0.01"))
    return rate, period, periods, discount, unit, duration_unit, total


def calculate_hotel_total_cents(details):
    return int(_calculate_hotel_price_components(details)[-1] * 100)


def calculate_hotel_price(details):
    rate, period, periods, discount, unit, duration_unit, total = (
        _calculate_hotel_price_components(details)
    )
    duration = "{} {}{}".format(periods, duration_unit, "" if periods == 1 else "s")
    return {
        "hotelPricePerPerson": "{} {}".format(format_zar(rate), unit),
        "hotelPricePeriod": period.replace("-", " ").title(),
        "hotelPriceDuration": duration,
        "hotelGroupDiscount": "{}%".format(discount),
        "hotelPriceTotal": format_zar(total),
    }


def _calculate_package_price_components(booking_type, details):
    cfg = BOOKING_PRICING_CONFIG.get(booking_type)
    if not cfg:
        return None
    option_value = details.get(cfg["option_field"])
    group_value = details.get(cfg["group_field"])
    if option_value not in cfg["option_rates"] or group_value not in cfg["group_multipliers"]:
        return None
    base_rate = Decimal(cfg["option_rates"][option_value])
    multiplier = Decimal(cfg["group_multipliers"][group_value])
    duration = 1
    period_field = cfg.get("period_field")
    if period_field and details.get(period_field) in cfg.get("period_rates", {}):
        total = Decimal(cfg["period_rates"][details[period_field]]).quantize(Decimal("0.01"))
        return cfg, duration, total
    if cfg["check_in_field"] and cfg["check_out_field"]:
        check_in = details.get(cfg["check_in_field"])
        check_out = details.get(cfg["check_out_field"])
        if check_in and check_out:
            duration = max(1, (date.fromisoformat(check_out) - date.fromisoformat(check_in)).days)
    elif booking_type == "accommodation" and details.get("accomCheckIn") and details.get("accomCheckOut"):
        duration = max(
            1,
            (date.fromisoformat(details["accomCheckOut"]) - date.fromisoformat(details["accomCheckIn"])).days,
        )
    total = (base_rate * multiplier * duration).quantize(Decimal("0.01"))
    return cfg, duration, total


def calculate_booking_total_cents(booking_type, details):
    if booking_type == "hotel":
        return calculate_hotel_total_cents(details)
    components = _calculate_package_price_components(booking_type, details)
    if not components:
        return None
    return int(components[2] * 100)


def calculate_booking_price(booking_type, details):
    if booking_type == "hotel":
        return calculate_hotel_price(details)
    components = _calculate_package_price_components(booking_type, details)
    if not components:
        return {}
    cfg, duration, total = components
    unit = cfg["unit"]
    period_field = cfg.get("period_field")
    if period_field and details.get(period_field) in cfg.get("period_labels", {}):
        duration_text = cfg["period_labels"][details[period_field]]
    else:
        duration_text = "{} {}{}".format(duration, unit, "" if duration == 1 else "s")
    return {
        cfg["duration_key"]: duration_text,
        cfg["price_total_key"]: format_zar(total),
    }


def add_booking_cart_item(user_id, booking_type, details):
    details["bookingReference"] = generate_booking_reference(booking_type)
    details.update(calculate_booking_price(booking_type, details))
    with closing(connect_database()) as connection:
        with connection:
            cursor = connection.execute(
                "INSERT INTO booking_cart_items (user_id, booking_type, details_json) "
                "VALUES (?, ?, ?)",
                (user_id, booking_type, json.dumps(details)),
            )
            item_id = cursor.lastrowid
            created_at = connection.execute(
                "SELECT created_at FROM booking_cart_items WHERE id = ?",
                (item_id,),
            ).fetchone()[0]
    return {"id": item_id, "bookingType": booking_type, "details": details, "createdAt": created_at}


def get_booking_cart(user_id):
    with closing(connect_database()) as connection:
        rows = connection.execute(
            "SELECT id, booking_type, details_json, created_at FROM booking_cart_items "
            "WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
    items = []
    for row in rows:
        details = json.loads(row[2])
        if row[1] != "hotel":
            try:
                details.update(calculate_booking_price(row[1], details))
            except (ValueError, KeyError):
                pass
        items.append({
            "id": row[0],
            "bookingType": row[1],
            "details": details,
            "createdAt": row[3],
        })
    return items


def remove_booking_cart_item(user_id, item_id):
    with closing(connect_database()) as connection:
        with connection:
            cursor = connection.execute(
                "DELETE FROM booking_cart_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            )
            return cursor.rowcount > 0


def get_booked_tickets(user_id):
    with closing(connect_database()) as connection:
        rows = connection.execute(
            "SELECT id, booking_reference, booking_type, details_json, amount_cents, created_at "
            "FROM credit_payments WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ).fetchall()
    return [
        {
            "id": row[0],
            "bookingReference": row[1],
            "bookingType": row[2],
            "details": json.loads(row[3]),
            "amountCents": row[4],
            "createdAt": row[5],
        }
        for row in rows
    ]


def get_credit_balance(user_id):
    with closing(connect_database()) as connection:
        row = connection.execute(
            "SELECT credit_balance_cents FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    if row is None:
        raise sqlite3.IntegrityError("Credit account was not found.")
    return row[0]


def pay_booking_cart_item(user_id, item_id):
    with closing(connect_database()) as connection:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            item = connection.execute(
                "SELECT booking_type, details_json FROM booking_cart_items "
                "WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            ).fetchone()
            if item is None:
                raise CartItemNotFoundError("That cart item was not found.")
            if item[0] not in ("hotel", "resort", "park", "accommodation"):
                raise CartError(
                    "This booking does not have a confirmed price yet, so it cannot be paid with credit."
                )

            stored_details = json.loads(item[1])
            booking_type, details = validate_cart_item({
                "bookingType": item[0],
                "details": stored_details,
            }, allow_legacy_single_period_without_date=True)
            details["bookingReference"] = stored_details.get("bookingReference") or generate_booking_reference(
                booking_type
            )
            amount_cents = calculate_booking_total_cents(booking_type, details)
            if amount_cents is None or amount_cents <= 0:
                raise CartError(
                    "This booking does not have a confirmed price yet, so it cannot be paid with credit."
                )
            details.update(calculate_booking_price(booking_type, details))
            balance_row = connection.execute(
                "SELECT credit_balance_cents, full_name, email FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            if balance_row is None:
                raise sqlite3.IntegrityError("Credit account was not found.")
            if balance_row[0] < amount_cents:
                raise InsufficientCreditError(
                    "Insufficient My Credit. Your balance is {}.".format(
                        format_zar(Decimal(balance_row[0]) / 100)
                    )
                )

            update = connection.execute(
                "UPDATE users SET credit_balance_cents = credit_balance_cents - ? "
                "WHERE id = ? AND credit_balance_cents >= ?",
                (amount_cents, user_id, amount_cents),
            )
            if update.rowcount != 1:
                raise InsufficientCreditError("There is not enough My Credit to pay for this booking.")
            connection.execute(
                "INSERT INTO credit_payments "
                "(user_id, booking_reference, booking_type, details_json, amount_cents) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    user_id,
                    details["bookingReference"],
                    booking_type,
                    json.dumps(details),
                    amount_cents,
                ),
            )
            # Add buy transaction record
            connection.execute(
                "INSERT INTO transactions "
                "(user_id, transaction_type, amount_cents, reference, description) "
                "VALUES (?, 'buy', ?, ?, ?)",
                (user_id, amount_cents, details["bookingReference"], f"Booking: {booking_type}"),
            )
            connection.execute(
                "DELETE FROM booking_cart_items WHERE id = ? AND user_id = ?",
                (item_id, user_id),
            )
            remaining_balance = balance_row[0] - amount_cents

    return {
        "bookingType": booking_type,
        "bookingReference": details["bookingReference"],
        "amountCents": amount_cents,
        "creditBalanceCents": remaining_balance,
        "customerName": balance_row[1],
        "customerEmail": balance_row[2],
        "bookingDetails": details,
    }


def refund_booked_ticket(user_id, payment_id):
    with closing(connect_database()) as connection:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT booking_reference, amount_cents FROM credit_payments "
                "WHERE id = ? AND user_id = ?",
                (payment_id, user_id),
            ).fetchone()
            if row is None:
                raise BookingNotFoundError("That booked ticket was not found.")
            booking_reference, amount_cents = row
            deleted = connection.execute(
                "DELETE FROM credit_payments WHERE id = ? AND user_id = ?",
                (payment_id, user_id),
            )
            if deleted.rowcount != 1:
                raise BookingNotFoundError("That booked ticket was not found.")
            updated = connection.execute(
                "UPDATE users SET credit_balance_cents = credit_balance_cents + ? "
                "WHERE id = ?",
                (amount_cents, user_id),
            )
            if updated.rowcount != 1:
                raise sqlite3.IntegrityError("Credit account was not found.")
            balance_row = connection.execute(
                "SELECT credit_balance_cents FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            if balance_row is None:
                raise sqlite3.IntegrityError("Credit account was not found.")
            # Add refund transaction record
            connection.execute(
                "INSERT INTO transactions "
                "(user_id, transaction_type, amount_cents, reference, description) "
                "VALUES (?, 'refund', ?, ?, ?)",
                (user_id, amount_cents, booking_reference, f"Refund for {booking_reference}"),
            )

    return {
        "id": payment_id,
        "bookingReference": booking_reference,
        "refundedAmountCents": amount_cents,
        "creditBalanceCents": balance_row[0],
    }


def add_transaction(user_id, transaction_type, amount_cents, reference, description=None):
    with closing(connect_database()) as connection:
        with connection:
            connection.execute(
                "INSERT INTO transactions "
                "(user_id, transaction_type, amount_cents, reference, description) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, transaction_type, amount_cents, reference, description),
            )
    return True


def get_user_transactions(user_id):
    with closing(connect_database()) as connection:
        rows = connection.execute(
            "SELECT id, transaction_type, amount_cents, reference, description, created_at "
            "FROM transactions WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()
    return [
        {
            "id": row[0],
            "type": row[1],
            "amountCents": row[2],
            "reference": row[3],
            "description": row[4],
            "createdAt": row[5],
        }
        for row in rows
    ]


def hash_password(password):
    salt = secrets.token_bytes(16)
    password_hash = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return "scrypt${}${}".format(salt.hex(), password_hash.hex())


def password_matches(password, stored_hash):
    try:
        algorithm, salt_hex, expected_hash = stored_hash.split("$", 2)
        if algorithm != "scrypt":
            return False
        actual_hash = hashlib.scrypt(
            password.encode("utf-8"),
            salt=bytes.fromhex(salt_hex),
            n=2**14,
            r=8,
            p=1,
        ).hex()
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual_hash, expected_hash)


def is_admin_email(email_address):
    if not isinstance(email_address, str):
        return False
    _, separator, domain = email_address.strip().lower().rpartition("@")
    return bool(separator) and domain == "dreamland.com"


def effective_role(stored_role, email_address):
    if stored_role == "admin" or is_admin_email(email_address):
        return "admin"
    return "user"


def create_session(data):
    if not isinstance(data, dict):
        raise SignInError("Enter a valid email address and password.")
    email_address = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")
    if (
        len(email_address) > 254
        or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email_address)
        or not isinstance(password, str)
        or len(password) > 256
    ):
        raise SignInError("The email or password is incorrect.")

    with closing(connect_database()) as connection:
        user = connection.execute(
            "SELECT id, full_name, password_hash, role, email FROM users "
            "WHERE lower(email) = ? AND is_active = 1",
            (email_address,),
        ).fetchone()
        if not user or not password_matches(password, user[2]):
            raise SignInError("The email or password is incorrect.")
        role = effective_role(user[3], user[4])
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode("ascii")).hexdigest()
        now = int(time.time())
        with connection:
            connection.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
            connection.execute(
                "INSERT INTO sessions (user_id, token_hash, expires_at) VALUES (?, ?, ?)",
                (user[0], token_hash, now + SESSION_LIFETIME_SECONDS),
            )
    return {"token": token, "fullName": user[1], "email": user[4], "role": role}


def get_session_user(token):
    if not token:
        return None
    token_hash = hashlib.sha256(token.encode("ascii", errors="ignore")).hexdigest()
    now = int(time.time())
    with closing(connect_database()) as connection:
        return connection.execute(
            "SELECT users.id, users.full_name, users.email "
            "FROM sessions JOIN users ON users.id = sessions.user_id "
            "WHERE sessions.token_hash = ? AND sessions.expires_at > ? "
            "AND users.is_active = 1",
            (token_hash, now),
        ).fetchone()


def get_user_role(user_id):
    with closing(connect_database()) as connection:
        row = connection.execute(
            "SELECT role, email FROM users WHERE id = ? AND is_active = 1",
            (user_id,),
        ).fetchone()
    if not row:
        return None
    return effective_role(row[0], row[1])


def get_admin_overview():
    with closing(connect_database()) as connection:
        user_rows = connection.execute(
            "SELECT u.id, u.full_name, u.email, u.phone, u.role, u.is_active, "
            "u.credit_balance_cents, u.created_at, u.updated_at, "
            "(SELECT COUNT(*) FROM credit_payments cp WHERE cp.user_id = u.id) "
            "FROM users u ORDER BY u.id DESC"
        ).fetchall()
        booking_rows = connection.execute(
            "SELECT cp.id, cp.user_id, u.full_name, u.email, cp.booking_reference, "
            "cp.booking_type, cp.details_json, cp.amount_cents, cp.created_at "
            "FROM credit_payments cp JOIN users u ON u.id = cp.user_id "
            "ORDER BY cp.created_at DESC, cp.id DESC"
        ).fetchall()
        tx_rows = connection.execute(
            "SELECT t.id, t.user_id, u.full_name, u.email, t.transaction_type, "
            "t.amount_cents, t.reference, t.description, t.created_at "
            "FROM transactions t JOIN users u ON u.id = t.user_id "
            "ORDER BY t.created_at DESC, t.id DESC LIMIT 200"
        ).fetchall()
        cart_count = connection.execute("SELECT COUNT(*) FROM booking_cart_items").fetchone()[0]

    tickets = []
    if TICKETS_DATABASE_PATH.is_file():
        with closing(connect_tickets_database()) as t_conn:
            has_table = t_conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'tickets'"
            ).fetchone()
            if has_table:
                ticket_rows = t_conn.execute(
                    "SELECT id, ticket_ref, full_name, email, phone, booking_type, "
                    "check_in_date, check_out_date, guests, package_type, special_requests, "
                    "status, user_id, created_at, updated_at "
                    "FROM tickets ORDER BY created_at DESC, id DESC"
                ).fetchall()
                tickets = [
                    {
                        "id": row[0],
                        "ticketRef": row[1],
                        "fullName": row[2],
                        "email": row[3] or "",
                        "phone": row[4],
                        "bookingType": row[5],
                        "checkInDate": row[6] or "",
                        "checkOutDate": row[7] or "",
                        "guests": row[8] or "",
                        "packageType": row[9] or "",
                        "specialRequests": row[10] or "",
                        "status": row[11],
                        "userId": row[12],
                        "createdAt": row[13],
                        "updatedAt": row[14],
                    }
                    for row in ticket_rows
                ]

    users = [
        {
            "id": row[0],
            "fullName": row[1],
            "email": row[2],
            "phone": row[3] or "",
            "role": effective_role(row[4], row[2]),
            "isActive": bool(row[5]),
            "creditBalanceCents": row[6],
            "createdAt": row[7],
            "updatedAt": row[8],
            "bookingsCount": row[9],
        }
        for row in user_rows
    ]
    bookings = []
    total_revenue_cents = 0
    for row in booking_rows:
        total_revenue_cents += row[7]
        try:
            details = json.loads(row[6])
        except (ValueError, TypeError):
            details = {}
        bookings.append(
            {
                "id": row[0],
                "userId": row[1],
                "userName": row[2],
                "userEmail": row[3],
                "bookingReference": row[4],
                "bookingType": row[5],
                "details": details,
                "amountCents": row[7],
                "createdAt": row[8],
            }
        )
    transactions = [
        {
            "id": row[0],
            "userId": row[1],
            "userName": row[2],
            "userEmail": row[3],
            "type": row[4],
            "amountCents": row[5],
            "reference": row[6],
            "description": row[7] or "",
            "createdAt": row[8],
        }
        for row in tx_rows
    ]

    return {
        "stats": {
            "totalUsers": len(users),
            "activeUsers": sum(1 for u in users if u["isActive"]),
            "adminUsers": sum(1 for u in users if u["role"] == "admin"),
            "totalBookings": len(bookings),
            "totalRevenueCents": total_revenue_cents,
            "cartItemsCount": cart_count,
            "totalTransactions": len(transactions),
            "totalTickets": len(tickets),
            "pendingTickets": sum(1 for t in tickets if t["status"] == "pending"),
        },
        "users": users,
        "bookings": bookings,
        "transactions": transactions,
        "tickets": tickets,
    }


def admin_update_user_status(acting_admin_id, target_user_id, is_active):
    if acting_admin_id == target_user_id and not is_active:
        raise AdminError("You cannot disable your own administrator account.")
    active_val = 1 if is_active else 0
    with closing(connect_database()) as connection:
        with connection:
            updated = connection.execute(
                "UPDATE users SET is_active = ?, updated_at = datetime('now') WHERE id = ?",
                (active_val, target_user_id),
            )
            if updated.rowcount != 1:
                raise UserNotFoundError("User account not found.")
            if not is_active:
                connection.execute("DELETE FROM sessions WHERE user_id = ?", (target_user_id,))
    return {"id": target_user_id, "isActive": bool(active_val)}


def admin_update_user_role(acting_admin_id, target_user_id, role):
    if role not in ("user", "admin"):
        raise AdminError("Role must be 'user' or 'admin'.")
    if acting_admin_id == target_user_id and role != "admin":
        raise AdminError("You cannot remove your own administrator role.")
    with closing(connect_database()) as connection:
        with connection:
            target = connection.execute(
                "SELECT email FROM users WHERE id = ?",
                (target_user_id,),
            ).fetchone()
            if not target:
                raise UserNotFoundError("User account not found.")
            if role != "admin" and is_admin_email(target[0]):
                raise AdminError("Accounts with @dreamland.com always have administrator role.")
            connection.execute(
                "UPDATE users SET role = ?, updated_at = datetime('now') WHERE id = ?",
                (role, target_user_id),
            )
    return {"id": target_user_id, "role": role}


def admin_adjust_user_credit(target_user_id, amount_cents, note=""):
    if not isinstance(amount_cents, int) or amount_cents <= 0 or amount_cents > 100_000_000:
        raise AdminError("Enter a valid positive credit amount up to ZAR 1,000,000.00.")
    clean_note = str(note or "").strip()[:160]
    reference = "ADM" + "".join(secrets.choice(BOOKING_REFERENCE_CHARACTERS) for _ in range(9))
    description = clean_note or f"Admin credit top-up of {format_zar(Decimal(amount_cents) / 100)}"
    with closing(connect_database()) as connection:
        with connection:
            updated = connection.execute(
                "UPDATE users SET credit_balance_cents = credit_balance_cents + ?, "
                "updated_at = datetime('now') WHERE id = ?",
                (amount_cents, target_user_id),
            )
            if updated.rowcount != 1:
                raise UserNotFoundError("User account not found.")
            row = connection.execute(
                "SELECT credit_balance_cents FROM users WHERE id = ?",
                (target_user_id,),
            ).fetchone()
            connection.execute(
                "INSERT INTO transactions "
                "(user_id, transaction_type, amount_cents, reference, description) "
                "VALUES (?, 'recharge', ?, ?, ?)",
                (target_user_id, amount_cents, reference, description),
            )
    return {
        "id": target_user_id,
        "creditBalanceCents": row[0],
        "reference": reference,
        "amountCents": amount_cents,
    }


def admin_refund_booking(payment_id):
    with closing(connect_database()) as connection:
        row = connection.execute(
            "SELECT user_id FROM credit_payments WHERE id = ?",
            (payment_id,),
        ).fetchone()
    if not row:
        raise BookingNotFoundError("That booked ticket was not found.")
    return refund_booked_ticket(row[0], payment_id)


def admin_update_ticket_status(ticket_id, status):
    if status not in ("pending", "confirmed", "cancelled", "completed"):
        raise AdminError("Choose a valid ticket status.")
    initialize_tickets_database()
    with closing(connect_tickets_database()) as connection:
        with connection:
            updated = connection.execute(
                "UPDATE tickets SET status = ?, updated_at = datetime('now') WHERE id = ?",
                (status, ticket_id),
            )
            if updated.rowcount != 1:
                raise TicketNotFoundError("Ticket not found.")
    return {"id": ticket_id, "status": status}


def delete_session(token):
    if not token:
        return
    token_hash = hashlib.sha256(token.encode("ascii", errors="ignore")).hexdigest()
    with closing(connect_database()) as connection:
        with connection:
            connection.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash,))


def create_password_reset_code(user_id):
    """Create a 5-digit password reset code for a user."""
    code = generate_verification_code()
    code_hash = hashlib.sha256(code.encode("ascii", errors="ignore")).hexdigest()
    now = int(time.time())
    expires_at = now + (15 * 60)  # 15 minutes
    with closing(connect_database()) as connection:
        with connection:
            # Delete any existing reset tokens for this user
            connection.execute("DELETE FROM password_reset_tokens WHERE user_id = ?", (user_id,))
            # Insert new code
            connection.execute(
                "INSERT INTO password_reset_tokens (user_id, token_hash, expires_at) VALUES (?, ?, ?)",
                (user_id, code_hash, expires_at),
            )
    return code


def validate_password_reset_code(code):
    """Validate a password reset code and return the user_id if valid."""
    if not code:
        return None
    code_hash = hashlib.sha256(code.encode("ascii", errors="ignore")).hexdigest()
    now = int(time.time())
    with closing(connect_database()) as connection:
        result = connection.execute(
            "SELECT user_id FROM password_reset_tokens WHERE token_hash = ? AND expires_at > ?",
            (code_hash, now),
        ).fetchone()
        return result[0] if result else None


def delete_password_reset_code(code):
    """Delete a password reset code after use."""
    if not code:
        return
    code_hash = hashlib.sha256(code.encode("ascii", errors="ignore")).hexdigest()
    with closing(connect_database()) as connection:
        with connection:
            connection.execute("DELETE FROM password_reset_tokens WHERE token_hash = ?", (code_hash,))


def validate_email_settings():
    host = os.environ.get("SMTP_HOST", "").strip()
    username = (os.environ.get("SMTP_USERNAME") or os.environ.get("SMTP_USER", "")).strip()
    password = os.environ.get("SMTP_PASSWORD") or os.environ.get("SMTP_PASS", "")
    sender = os.environ.get("SMTP_FROM", "").strip() or username
    if not host or not sender:
        raise EmailConfigurationError("Email delivery is not configured. Please contact the site administrator.")
    try:
        port = int(os.environ.get("SMTP_PORT", "587"))
    except ValueError as exc:
        raise EmailConfigurationError("SMTP_PORT must be a valid port number.") from exc
    if not 1 <= port <= 65535:
        raise EmailConfigurationError("SMTP_PORT must be between 1 and 65535.")
    # Require username and password for authentication
    if not username or not password:
        raise EmailConfigurationError("SMTP_USERNAME and SMTP_PASSWORD must be configured for email delivery.")
    return host, port, sender, username, password


def generate_verification_code():
    return "".join(secrets.choice(VERIFICATION_CODE_CHARACTERS) for _ in range(5))


def _send_email_messages(messages):
    host, port, sender, username, password = validate_email_settings()
    context = ssl.create_default_context()
    use_ssl = os.environ.get("SMTP_USE_SSL", "").lower() in ("1", "true", "yes")
    if use_ssl:
        smtp = smtplib.SMTP_SSL(host, port, timeout=20, context=context)
    else:
        smtp = smtplib.SMTP(host, port, timeout=20)
    with smtp:
        if not use_ssl:
            smtp.ehlo()
            smtp.starttls(context=context)
            smtp.ehlo()
        if username:
            smtp.login(username, password)
        for message in messages:
            message["From"] = sender
            smtp.send_message(message)


def send_verification_email(email_address, full_name, verification_code):
    message = EmailMessage()
    message["Subject"] = "Your Dreamland verification code"
    message["To"] = email_address
    message.set_content((
        "Hello {},\n\n"
        "Your Dreamland email verification code is:\n\n"
        "{}\n\n"
        "Enter this 5-character code in the registration form. It expires in 10 minutes.\n"
        "If you did not create an account, you can ignore this email.\n"
    ).format(full_name, verification_code))
    _send_email_messages([message])


def send_password_reset_email(email_address, full_name, reset_code):
    message = EmailMessage()
    message["Subject"] = "Your Dreamland password reset code"
    message["To"] = email_address
    message.set_content((
        "Hello {},\n\n"
        "You requested to reset your Dreamland password. Your password reset code is:\n\n"
        "{}\n\n"
        "Enter this 5-character code in the password reset form. It expires in 15 minutes.\n"
        "If you did not request a password reset, you can ignore this email.\n"
    ).format(full_name, reset_code))
    _send_email_messages([message])


def _format_display_date(iso_date):
    months = (
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    )
    parsed = date.fromisoformat(iso_date)
    return "{} {} {}".format(parsed.day, months[parsed.month - 1], parsed.year)


def send_booking_payment_emails(email_address, booking_details, booking_reference, booking_type="hotel"):
    if booking_type == "hotel":
        name = " ".join(booking_details["hotelName"].split())
        room_types = {
            "standard": "Standard",
            "deluxe": "Deluxe",
            "family": "Family",
            "suite": "Suite",
        }
        room = room_types[booking_details["hotelRoom"]]
        period = booking_details["hotelPeriod"].replace("-", " ").title()
        check_in = booking_details.get("hotelCheckIn")
        check_out = booking_details.get("hotelCheckOut")
        hotel_date = booking_details.get("hotelDate")
        if check_in and check_out:
            booking_slot = "{} - {}".format(
                _format_display_date(check_in),
                _format_display_date(check_out),
            )
        elif hotel_date:
            booking_slot = _format_display_date(hotel_date)
        else:
            booking_slot = "{} booking (dates not specified)".format(period)

        subject = "Dreamland Hotel Booking Confirmation"
        confirmation_text = (
            "{} here is the confirmation for your Dreamland Hotel Booking. "
            "Your reference is {}.".format(name, booking_reference)
        )
        date_label = "Date" if hotel_date else "Check-In-Slot"
        ticket_lines = (
            ("Name", name),
            ("Booking Type", "Hotel"),
            ("Room Type", "{} [{}]".format(room, period)),
            ("Guests", booking_details["hotelGuests"]),
            (date_label, booking_slot),
            ("Ticket ID", booking_reference),
        )
        plain_heading = "WELCOME TO DREAMLAND HOTEL"
        html_heading = "Welcome to Dreamland Hotel"
        html_intro = "Your hotel booking is confirmed."
        details_subject = "Welcome to Dreamland Hotel - {}".format(booking_reference)
    else:
        cfg = BOOKING_PRICING_CONFIG[booking_type]
        name = " ".join(booking_details[cfg["name_field"]].split())
        option_value = booking_details[cfg["option_field"]]
        option_label = cfg["option_labels"].get(option_value, option_value)
        guests_value = booking_details[cfg["group_field"]]
        if booking_type == "park":
            date_label = "Visit Date"
            booking_slot = _format_display_date(booking_details["parkVisitDate"])
        elif booking_type == "accommodation" and booking_details.get("accomPeriod"):
            date_label = "Stay Period"
            booking_slot = cfg["period_labels"].get(
                booking_details["accomPeriod"], booking_details["accomPeriod"]
            )
        else:
            date_label = "Check-In-Slot"
            check_in_key = cfg["check_in_field"] or "accomCheckIn"
            check_out_key = cfg["check_out_field"] or "accomCheckOut"
            booking_slot = "{} - {}".format(
                _format_display_date(booking_details[check_in_key]),
                _format_display_date(booking_details[check_out_key]),
            )

        subject = cfg["subject"]
        confirmation_text = (
            "{} here is the confirmation for your Elsima {} Booking. "
            "Your reference is {}.".format(name, booking_type.title(), booking_reference)
        )
        ticket_lines = (
            ("Name", name),
            ("Booking Type", booking_type.title()),
            (cfg["option_title"], option_label),
            (cfg["guests_title"], guests_value),
            (date_label, booking_slot),
            ("Ticket ID", booking_reference),
        )
        plain_heading = cfg["heading"].upper()
        html_heading = cfg["heading"]
        html_intro = cfg["intro"]
        details_subject = "{} - {}".format(cfg["heading"], booking_reference)

    confirmation = EmailMessage()
    confirmation["Subject"] = subject
    confirmation["To"] = email_address
    confirmation.set_content(confirmation_text)

    plain_text = [
        plain_heading,
        "",
        "Booking details:",
    ]
    plain_text.extend("{}: {}".format(label, value) for label, value in ticket_lines)
    plain_text.extend(("", "Thank you for choosing Dreamland."))
    escaped_rows = "".join(
        '<tr><td style="padding:12px 14px;border-bottom:1px solid #e6eceb;'
        'color:#526260;font-size:14px;width:38%;">{}</td>'
        '<td style="padding:12px 14px;border-bottom:1px solid #e6eceb;'
        'color:#183b38;font-size:14px;font-weight:600;">{}</td></tr>'.format(
            escape_html(label),
            escape_html(value),
        )
        for label, value in ticket_lines
    )
    html_content = (
        '<!doctype html><html><body style="margin:0;padding:0;background:#f2f6f5;'
        'font-family:Arial,Helvetica,sans-serif;color:#183b38;">'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" '
        'style="background:#f2f6f5;padding:28px 12px;"><tr><td align="center">'
        '<table role="presentation" width="600" cellspacing="0" cellpadding="0" '
        'style="width:100%;max-width:600px;background:#ffffff;border:1px solid #e1e9e7;'
        'border-radius:12px;overflow:hidden;">'
        '<tr><td style="padding:30px 28px;background:#155e59;color:#ffffff;">'
        '<p style="margin:0 0 8px;font-size:11px;letter-spacing:2px;'
        'text-transform:uppercase;color:#c9e6df;">Booking confirmation</p>'
        '<h1 style="margin:0;font-size:26px;line-height:1.3;color:#ffffff;">'
        '{}</h1>'
        '<p style="margin:10px 0 0;font-size:14px;line-height:1.6;color:#e5f2ef;">'
        '{}</p></td></tr>'
        '<tr><td style="padding:26px 28px 12px;">'
        '<h2 style="margin:0 0 14px;font-size:17px;color:#183b38;">Booking details</h2>'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" '
        'style="border:1px solid #e6eceb;border-radius:8px;border-collapse:separate;'
        'border-spacing:0;">{}</table></td></tr>'
        '<tr><td style="padding:18px 28px 26px;color:#526260;font-size:14px;'
        'line-height:1.6;">Thank you for choosing Dreamland. We look forward to '
        'welcoming you.</td></tr>'
        '<tr><td style="padding:14px 28px;background:#f7f9f8;color:#73817f;'
        'font-size:12px;">Please keep your ticket ID for your records.</td></tr>'
        '</table></td></tr></table></body></html>'
    ).format(escape_html(html_heading), escape_html(html_intro), escaped_rows)
    details_email = EmailMessage()
    details_email["Subject"] = details_subject
    details_email["To"] = email_address
    details_email.set_content("\n".join(plain_text))
    details_email.add_alternative(html_content, subtype="html")
    _send_email_messages([confirmation, details_email])


def create_registration(data):
    if not isinstance(data, dict):
        raise RegistrationError("Please submit valid registration details.")

    full_name = str(data.get("fullName", "")).strip()
    email_address = str(data.get("email", "")).strip().lower()
    phone = str(data.get("phone", "")).strip()
    password = data.get("password", "")

    if not full_name or len(full_name) > 150:
        raise RegistrationError("Enter your name (up to 150 characters).")
    if len(email_address) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email_address):
        raise RegistrationError("Enter a valid email address.")
    if len(phone) > 32:
        raise RegistrationError("The cell number must be 32 characters or fewer.")
    if not isinstance(password, str) or len(password) < 8 or len(password) > 256:
        raise RegistrationError("Your password must be between 8 and 256 characters.")

    if "verificationCode" in data:
        return verify_registration_code(
            email_address,
            password,
            data.get("verificationCode"),
        )

    validate_email_settings()
    verification_code = generate_verification_code()
    code_hash = hashlib.sha256(verification_code.encode("ascii")).hexdigest()
    now = int(time.time())
    expires_at = now + CODE_LIFETIME_SECONDS
    created_user = False

    try:
        with closing(connect_database()) as connection:
            with connection:
                existing_user = connection.execute(
                    "SELECT id, is_active, password_hash, full_name FROM users WHERE lower(email) = ?",
                    (email_address,),
                ).fetchone()
                if existing_user:
                    user_id, is_active, stored_hash, full_name = existing_user
                    if is_active:
                        raise RegistrationError("An account with this email is already registered.")
                    if not password_matches(password, stored_hash):
                        raise RegistrationError("The registration details do not match the pending account.")
                    prior_token = connection.execute(
                        "SELECT expires_at, CAST(strftime('%s', created_at) AS INTEGER) "
                        "FROM email_verification_tokens WHERE user_id = ?",
                        (user_id,),
                    ).fetchone()
                    if prior_token and prior_token[0] > now and now - prior_token[1] < 60:
                        return {
                            "stage": "code_sent",
                            "message": "A verification code was already sent. Enter it below.",
                        }
                    connection.execute(
                        "INSERT INTO email_verification_tokens "
                        "(user_id, token_hash, expires_at, attempts) VALUES (?, ?, ?, 0) "
                        "ON CONFLICT(user_id) DO UPDATE SET "
                        "token_hash = excluded.token_hash, expires_at = excluded.expires_at, "
                        "created_at = datetime('now'), attempts = 0",
                        (user_id, code_hash, expires_at),
                    )
                else:
                    cursor = connection.execute(
                        "INSERT INTO users (full_name, email, phone, password_hash, role, is_active) "
                        "VALUES (?, ?, ?, ?, ?, 0)",
                        (
                            full_name,
                            email_address,
                            phone or None,
                            hash_password(password),
                            effective_role("user", email_address),
                        ),
                    )
                    user_id = cursor.lastrowid
                    created_user = True
                    connection.execute(
                        "INSERT INTO email_verification_tokens "
                        "(user_id, token_hash, expires_at, attempts) VALUES (?, ?, ?, 0)",
                        (user_id, code_hash, expires_at),
                    )
    except sqlite3.IntegrityError:
        raise RegistrationError("An account with this email is already registered or awaiting verification.")

    try:
        send_verification_email(email_address, full_name, verification_code)
    except Exception as exc:
        logging.exception("Could not send account verification email")
        with closing(connect_database()) as connection:
            with connection:
                connection.execute(
                    "DELETE FROM email_verification_tokens WHERE user_id = ? AND token_hash = ?",
                    (user_id, code_hash),
                )
                if created_user:
                    connection.execute("DELETE FROM users WHERE id = ? AND is_active = 0", (user_id,))
        raise EmailConfigurationError(
            "We could not send the verification email. Please try again later."
        ) from exc

    return {
        "stage": "code_sent",
        "message": "A 5-character verification code was sent to your email. Enter it below.",
    }


def verify_registration_code(email_address, password, code):
    if not isinstance(code, str) or not re.fullmatch(r"[A-Z0-9]{5}", code):
        raise RegistrationError("Enter the 5-character code from your email.")

    code_hash = hashlib.sha256(code.encode("ascii")).hexdigest()
    failure_message = None
    now = int(time.time())
    with closing(connect_database()) as connection:
        with connection:
            user = connection.execute(
                "SELECT id, is_active, password_hash FROM users WHERE lower(email) = ?",
                (email_address,),
            ).fetchone()
            if not user or user[1] or not password_matches(password, user[2]):
                failure_message = "The verification code or registration details are incorrect."
            else:
                user_id = user[0]
                code_row = connection.execute(
                    "SELECT token_hash, expires_at, attempts "
                    "FROM email_verification_tokens WHERE user_id = ?",
                    (user_id,),
                ).fetchone()
                if not code_row:
                    failure_message = "The code is missing or expired. Request a new code."
                elif code_row[1] <= now:
                    connection.execute(
                        "DELETE FROM email_verification_tokens WHERE user_id = ?",
                        (user_id,),
                    )
                    failure_message = "The code expired. Request a new code."
                elif not hmac.compare_digest(code_row[0], code_hash):
                    attempts = code_row[2] + 1
                    if attempts >= MAX_CODE_ATTEMPTS:
                        connection.execute(
                            "DELETE FROM email_verification_tokens WHERE user_id = ?",
                            (user_id,),
                        )
                        failure_message = "Too many incorrect attempts. Request a new code."
                    else:
                        connection.execute(
                            "UPDATE email_verification_tokens SET attempts = ? WHERE user_id = ?",
                            (attempts, user_id),
                        )
                        failure_message = "That code is incorrect. Check your email and try again."
                else:
                    connection.execute(
                        "UPDATE users SET is_active = 1, updated_at = datetime('now') WHERE id = ?",
                        (user_id,),
                    )
                    connection.execute(
                        "DELETE FROM email_verification_tokens WHERE user_id = ?",
                        (user_id,),
                    )

    if failure_message:
        raise RegistrationError(failure_message)
    return {
        "stage": "verified",
        "message": "Email verified. Your account is ready.",
    }


def registration_request_allowed(client_ip):
    now = time.monotonic()
    with _rate_lock:
        recent_requests = [
            timestamp
            for timestamp in _registration_requests.get(client_ip, [])
            if now - timestamp < REGISTRATION_RATE_WINDOW
        ]
        if len(recent_requests) >= MAX_REGISTRATIONS_PER_IP:
            _registration_requests[client_ip] = recent_requests
            return False
        recent_requests.append(now)
        _registration_requests[client_ip] = recent_requests
        if len(_registration_requests) > 10000:
            stale_ips = [
                ip for ip, timestamps in _registration_requests.items()
                if not timestamps or now - timestamps[-1] >= REGISTRATION_RATE_WINDOW
            ]
            for ip in stale_ips:
                _registration_requests.pop(ip, None)
    return True


class RequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        request_path = urlsplit(self.path).path
        logging.info(f"Processing GET request for: {request_path}")
        
        # Test endpoint
        if request_path == "/api/test":
            self.send_json(200, {"message": "API is working"})
            return
        
        # Handle API routes first before file serving
        # Pricing endpoint (public, no auth required)
        if request_path == "/api/pricing":
            logging.info("Handling pricing endpoint")
            try:
                with closing(connect_database()) as connection:
                    rooms = connection.execute(
                        "SELECT room_type, room_name, price_cents, description FROM room_pricing WHERE is_active = 1 ORDER BY price_cents"
                    ).fetchall()
                    pricing = [
                        {
                            "type": row[0],
                            "name": row[1],
                            "priceCents": row[2],
                            "price": f"R{row[2]/100:.2f}",
                            "description": row[3]
                        }
                        for row in rooms
                    ]
                self.send_json(200, {"rooms": pricing})
                logging.info(f"Returning {len(pricing)} rooms")
            except sqlite3.Error as e:
                logging.exception("Could not load pricing")
                self.send_json(500, {"error": "Could not load pricing data.", "details": str(e)})
            return
        if request_path == "/api/admin/overview":
            logging.info("Handling pricing endpoint")
            try:
                with closing(connect_database()) as connection:
                    rooms = connection.execute(
                        "SELECT room_type, room_name, price_cents, description FROM room_pricing WHERE is_active = 1 ORDER BY price_cents"
                    ).fetchall()
                    pricing = [
                        {
                            "type": row[0],
                            "name": row[1],
                            "priceCents": row[2],
                            "price": f"R{row[2]/100:.2f}",
                            "description": row[3]
                        }
                        for row in rooms
                    ]
                self.send_json(200, {"rooms": pricing})
            except sqlite3.Error as e:
                logging.exception("Could not load pricing")
                self.send_json(500, {"error": "Could not load pricing data.", "details": str(e)})
            return
        if request_path == "/api/admin/overview":
            try:
                with closing(connect_database()) as connection:
                    rooms = connection.execute(
                        "SELECT room_type, room_name, price_cents, description FROM room_pricing WHERE is_active = 1 ORDER BY price_cents"
                    ).fetchall()
                    pricing = [
                        {
                            "type": row[0],
                            "name": row[1],
                            "priceCents": row[2],
                            "price": f"R{row[2]/100:.2f}",
                            "description": row[3]
                        }
                        for row in rooms
                    ]
                self.send_json(200, {"rooms": pricing})
            except sqlite3.Error:
                logging.exception("Could not load pricing")
                self.send_json(500, {"error": "Could not load pricing data."})
            return
        if request_path == "/api/admin/overview":
            admin_user = self.require_admin()
            if not admin_user:
                return
            try:
                overview = get_admin_overview()
            except sqlite3.Error:
                logging.exception("Could not load admin overview")
                self.send_json(500, {"error": "Could not load admin dashboard data."})
                return
            overview["admin"] = {
                "id": admin_user[0],
                "fullName": admin_user[1],
                "email": admin_user[2],
            }
            self.send_json(200, overview)
            return
        if request_path == "/api/transactions":
            user = get_session_user(self.session_token())
            if not user:
                self.send_json(401, {"error": "Please sign in to view your transactions."})
                return
            try:
                transactions = get_user_transactions(user[0])
            except sqlite3.Error:
                logging.exception("Could not load transactions")
                self.send_json(500, {"error": "We could not load your transactions. Please try again."})
                return
            self.send_json(200, {"transactions": transactions})
            return
        if request_path == "/api/credit":
            user = get_session_user(self.session_token())
            if not user:
                self.send_json(401, {"error": "Please sign in to view your credit balance."})
                return
            try:
                balance = get_credit_balance(user[0])
            except sqlite3.Error:
                logging.exception("Could not load credit balance")
                self.send_json(500, {"error": "We could not load your credit balance. Please try again."})
                return
            self.send_json(200, {"creditBalanceCents": balance})
            return
        if request_path == "/api/cart":
            user = get_session_user(self.session_token())
            if not user:
                self.send_json(401, {"error": "Please sign in to view your cart."})
                return
            try:
                items = get_booking_cart(user[0])
            except sqlite3.Error:
                logging.exception("Could not load booking cart")
                self.send_json(500, {"error": "We could not load your cart. Please try again."})
                return
            try:
                balance = get_credit_balance(user[0])
            except sqlite3.Error:
                logging.exception("Could not load credit balance")
                self.send_json(500, {"error": "We could not load your credit balance. Please try again."})
                return
            self.send_json(200, {
                "items": items,
                "count": len(items),
                "creditBalanceCents": balance,
            })
            return
        if request_path == "/api/bookings":
            user = get_session_user(self.session_token())
            if not user:
                self.send_json(401, {"error": "Please sign in to view your recent booked tickets."})
                return
            try:
                tickets = get_booked_tickets(user[0])
            except sqlite3.Error:
                logging.exception("Could not load booked tickets")
                self.send_json(500, {"error": "We could not load your bookings. Please try again."})
                return
            self.send_json(200, {
                "tickets": tickets,
                "count": len(tickets),
            })
            return
        if request_path == "/api/session":
            user = get_session_user(self.session_token())
            if not user:
                self.send_json(401, {"error": "Please sign in."})
                return
            role = get_user_role(user[0])
            self.send_json(200, {
                "fullName": user[1],
                "email": user[2],
                "role": role,
                "isAdmin": role == "admin",
            })
            return
        if request_path == "/api/user":
            user = get_session_user(self.session_token())
            if not user:
                self.send_json(401, {"error": "Please sign in."})
                return
            try:
                with closing(connect_database()) as connection:
                    user_row = connection.execute(
                        "SELECT full_name, email, phone, created_at FROM users WHERE id = ?",
                        (user[0],),
                    ).fetchone()
                    if not user_row:
                        self.send_json(404, {"error": "User not found."})
                        return
                    total_bookings = connection.execute(
                        "SELECT COUNT(*) FROM credit_payments WHERE user_id = ?",
                        (user[0],),
                    ).fetchone()[0]
                self.send_json(200, {
                    "fullName": user_row[0],
                    "email": user_row[1],
                    "phone": user_row[2] or "N/A",
                    "memberSince": user_row[3],
                    "totalBookings": total_bookings,
                })
            except sqlite3.Error:
                logging.exception("Could not load user profile")
                self.send_json(500, {"error": "Could not load profile. Please try again."})
                return
        if request_path == "/user_menu.html" and not get_session_user(self.session_token()):
            self.send_response(303)
            self.send_header("Location", "/")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return
        if request_path == "/admin.html":
            user = get_session_user(self.session_token())
            if not user:
                self.send_response(303)
                self.send_header("Location", "/index.html")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return
            if get_user_role(user[0]) != "admin":
                self.send_response(303)
                self.send_header("Location", "/user_menu.html")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return
        # Serve static files
        super().do_GET()

    def translate_path(self, path):
        # Don't translate API paths - let do_GET handle them
        request_path = unquote(urlsplit(path).path)
        if request_path.startswith("/api/"):
            return str(ROOT / "__api_placeholder__")
        
        public_files = {
            "/": "index.html",
            "/index.html": "index.html",
            "/bookings.html": "bookings.html",
            "/user_menu.html": "user_menu.html",
            "/admin.html": "admin.html",
            "/bookings-drawer.js": "bookings-drawer.js",
            "/kyliee.js": "kyliee.js",
        }
        filename = public_files.get(request_path)
        if filename is None:
            return str(ROOT / "__not_public_file__")
        return str(ROOT / filename)

    def log_message(self, format_string, *args):
        safe_path = urlsplit(self.path).path
        logging.info("%s %s %s", self.client_address[0], self.command, safe_path)

    def send_json(self, status_code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def session_token(self):
        for item in self.headers.get("Cookie", "").split(";"):
            name, separator, value = item.strip().partition("=")
            if separator and name == "dreamland_session":
                return value
        return ""

    def require_admin(self):
        user = get_session_user(self.session_token())
        if not user:
            self.send_json(401, {"error": "Please sign in with an administrator account."})
            return None
        try:
            role = get_user_role(user[0])
        except sqlite3.Error:
            logging.exception("Could not verify administrator role")
            self.send_json(500, {"error": "Could not verify administrator permissions."})
            return None
        if role != "admin":
            self.send_json(403, {"error": "Administrator permissions are required."})
            return None
        return user

    def read_json_body(self):
        if not self.headers.get("Content-Type", "").lower().startswith("application/json"):
            self.send_json(415, {"error": "Send request details as JSON."})
            return None
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            content_length = 0
        if content_length <= 0 or content_length > MAX_REQUEST_BYTES:
            self.send_json(413, {"error": "The request is empty or too large."})
            return None
        try:
            data = json.loads(self.rfile.read(content_length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json(400, {"error": "Send valid JSON data."})
            return None
        if not isinstance(data, dict):
            self.send_json(400, {"error": "Send a JSON object."})
            return None
        return data


    def do_POST(self):
        request_path = urlsplit(self.path).path
        if request_path == "/api/logout":
            delete_session(self.session_token())
            self.send_response(204)
            self.send_header(
                "Set-Cookie",
                "dreamland_session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0",
            )
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return
        if request_path == "/api/recharge":
            user = get_session_user(self.session_token())
            if not user:
                self.send_json(401, {"error": "Please sign in to recharge your credit."})
                return
            try:
                content_length = int(self.headers.get("Content-Length", 0))
                if content_length > MAX_REQUEST_BYTES:
                    self.send_json(413, {"error": "Request too large."})
                    return
                body = self.rfile.read(content_length)
                data = json.loads(body.decode("utf-8", errors="replace"))
                amount_cents = int(data.get("amountCents", 0))
                if amount_cents <= 0:
                    self.send_json(400, {"error": "Invalid recharge amount."})
                    return
                reference = "RCH" + "".join(secrets.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") for _ in range(9))
                with closing(connect_database()) as connection:
                    with connection:
                        connection.execute(
                            "UPDATE users SET credit_balance_cents = credit_balance_cents + ? WHERE id = ?",
                            (amount_cents, user[0]),
                        )
                        add_transaction(
                            user[0],
                            "recharge",
                            amount_cents,
                            reference,
                            f"Credit recharge of {format_zar(Decimal(amount_cents) / 100)}",
                        )
                balance = get_credit_balance(user[0])
                self.send_json(200, {
                    "reference": reference,
                    "amountCents": amount_cents,
                    "creditBalanceCents": balance,
                })
            except (json.JSONDecodeError, ValueError, KeyError):
                self.send_json(400, {"error": "Invalid request data."})
                return
            except sqlite3.Error:
                logging.exception("Could not process recharge")
                self.send_json(500, {"error": "We could not process your recharge. Please try again."})
                return
        if request_path == "/api/password-reset/request":
            try:
                content_length = int(self.headers.get("Content-Length", 0))
                if content_length > MAX_REQUEST_BYTES:
                    self.send_json(413, {"error": "Request too large."})
                    return
                body = self.rfile.read(content_length)
                data = json.loads(body.decode("utf-8", errors="replace"))
                email = str(data.get("email", "")).strip().lower()
                phone = str(data.get("phone", "")).strip()
                method = data.get("method", "email")
                
                if not email and not phone:
                    self.send_json(400, {"error": "Please provide an email address or phone number."})
                    return
                
                if method == "phone":
                    self.send_json(400, {"error": "Phone recovery is not yet implemented. Please use email."})
                    return
                
                with closing(connect_database()) as connection:
                    if method == "email" and email:
                        user = connection.execute(
                            "SELECT id, full_name FROM users WHERE lower(email) = ? AND is_active = 1",
                            (email,),
                        ).fetchone()
                    else:
                        self.send_json(400, {"error": "Invalid recovery method."})
                        return
                    
                    if not user:
                        # Don't reveal whether user exists for security
                        self.send_json(200, {"message": "If an account exists, recovery instructions have been sent."})
                        return
                    
                    # Create reset code (5-digit alphanumeric)
                    reset_code = create_password_reset_code(user[0])
                    
                    # Try to send email
                    try:
                        send_password_reset_email(email, user[1], reset_code)
                        self.send_json(200, {
                            "message": "A 5-character password reset code has been sent to your email. Enter it below.",
                        })
                    except EmailConfigurationError:
                        # Email not configured - return code for testing
                        logging.info(f"Password reset code for user {user[0]}: {reset_code}")
                        self.send_json(200, {
                            "message": "A 5-character password reset code has been sent to your email. Enter it below.",
                            "resetCode": reset_code,  # Only for testing when email is not configured
                        })
            except (json.JSONDecodeError, ValueError, KeyError):
                self.send_json(400, {"error": "Invalid request data."})
                return
            except sqlite3.Error:
                logging.exception("Could not process password reset request")
                self.send_json(500, {"error": "We could not process your request. Please try again."})
                return
        if request_path == "/api/password-reset/confirm":
            try:
                content_length = int(self.headers.get("Content-Length", 0))
                if content_length > MAX_REQUEST_BYTES:
                    self.send_json(413, {"error": "Request too large."})
                    return
                body = self.rfile.read(content_length)
                data = json.loads(body.decode("utf-8", errors="replace"))
                code = data.get("code", "")
                new_password = data.get("password", "")
                
                if not code or not new_password:
                    self.send_json(400, {"error": "Code and new password are required."})
                    return
                
                if len(new_password) < 8:
                    self.send_json(400, {"error": "Password must be at least 8 characters."})
                    return
                
                user_id = validate_password_reset_code(code)
                if not user_id:
                    self.send_json(400, {"error": "Invalid or expired reset code."})
                    return
                
                # Update password
                new_password_hash = hash_password(new_password)
                with closing(connect_database()) as connection:
                    with connection:
                        connection.execute(
                            "UPDATE users SET password_hash = ?, updated_at = datetime('now') WHERE id = ?",
                            (new_password_hash, user_id),
                        )
                        # Delete the used code (using the same connection)
                        code_hash = hashlib.sha256(code.encode("ascii", errors="ignore")).hexdigest()
                        connection.execute("DELETE FROM password_reset_tokens WHERE token_hash = ?", (code_hash,))
                        # Delete all sessions for this user to force re-login
                        connection.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
                
                self.send_json(200, {"message": "Password has been reset successfully."})
            except (json.JSONDecodeError, ValueError, KeyError):
                self.send_json(400, {"error": "Invalid request data."})
                return
            except sqlite3.Error:
                logging.exception("Could not process password reset confirmation")
                self.send_json(500, {"error": "We could not reset your password. Please try again."})
                return
        # Return early for password reset endpoints
        if request_path in ("/api/password-reset/request", "/api/password-reset/confirm"):
            return
        payment_match = re.fullmatch(r"/api/cart/([1-9]\d*)/pay", request_path)
        if payment_match:
            user = get_session_user(self.session_token())
            if not user:
                self.send_json(401, {"error": "Please sign in to pay for this booking."})
                return
            try:
                payment = pay_booking_cart_item(user[0], int(payment_match.group(1)))
            except CartItemNotFoundError as exc:
                self.send_json(404, {"error": str(exc)})
                return
            except InsufficientCreditError as exc:
                self.send_json(402, {"error": str(exc)})
                return
            except CartError as exc:
                self.send_json(400, {"error": str(exc)})
                return
            except sqlite3.Error:
                logging.exception("Could not pay for booking with credit")
                self.send_json(500, {"error": "We could not process this payment. Please try again."})
                return
            customer_email = payment.pop("customerEmail")
            payment.pop("customerName")
            booking_details = payment.pop("bookingDetails")
            booking_type = payment.pop("bookingType", "hotel")
            email_sent = True
            try:
                send_booking_payment_emails(
                    customer_email,
                    booking_details,
                    payment["bookingReference"],
                    booking_type,
                )
            except (EmailConfigurationError, OSError, smtplib.SMTPException):
                logging.exception(
                    "Payment succeeded but Dreamland booking confirmation emails could not be sent"
                )
                email_sent = False
            payment["emailSent"] = email_sent
            self.send_json(200, payment)
            return
        refund_match = re.fullmatch(r"/api/bookings/([1-9]\d*)/refund", request_path)
        if refund_match:
            user = get_session_user(self.session_token())
            if not user:
                self.send_json(401, {"error": "Please sign in to refund this booking."})
                return
            try:
                refund = refund_booked_ticket(user[0], int(refund_match.group(1)))
            except BookingNotFoundError as exc:
                self.send_json(404, {"error": str(exc)})
                return
            except sqlite3.Error:
                logging.exception("Could not refund booked ticket")
                self.send_json(500, {"error": "We could not process this refund. Please try again."})
                return
            self.send_json(200, refund)
            return
        admin_status_match = re.fullmatch(r"/api/admin/users/([1-9]\d*)/status", request_path)
        if admin_status_match:
            admin_user = self.require_admin()
            if not admin_user:
                return
            data = self.read_json_body()
            if data is None:
                return
            if not isinstance(data.get("isActive"), bool):
                self.send_json(400, {"error": "Provide isActive as a boolean."})
                return
            try:
                result = admin_update_user_status(
                    admin_user[0], int(admin_status_match.group(1)), data["isActive"]
                )
            except AdminError as exc:
                self.send_json(400, {"error": str(exc)})
                return
            except UserNotFoundError as exc:
                self.send_json(404, {"error": str(exc)})
                return
            except sqlite3.Error:
                logging.exception("Could not update user status")
                self.send_json(500, {"error": "Could not update user status."})
                return
            self.send_json(200, result)
            return
        admin_role_match = re.fullmatch(r"/api/admin/users/([1-9]\d*)/role", request_path)
        if admin_role_match:
            admin_user = self.require_admin()
            if not admin_user:
                return
            data = self.read_json_body()
            if data is None:
                return
            try:
                result = admin_update_user_role(
                    admin_user[0], int(admin_role_match.group(1)), data.get("role")
                )
            except AdminError as exc:
                self.send_json(400, {"error": str(exc)})
                return
            except UserNotFoundError as exc:
                self.send_json(404, {"error": str(exc)})
                return
            except sqlite3.Error:
                logging.exception("Could not update user role")
                self.send_json(500, {"error": "Could not update user role."})
                return
            self.send_json(200, result)
            return
        admin_credit_match = re.fullmatch(r"/api/admin/users/([1-9]\d*)/credit", request_path)
        if admin_credit_match:
            admin_user = self.require_admin()
            if not admin_user:
                return
            data = self.read_json_body()
            if data is None:
                return
            amount_cents = data.get("amountCents")
            if isinstance(amount_cents, bool) or not isinstance(amount_cents, int):
                self.send_json(400, {"error": "Provide amountCents as an integer."})
                return
            try:
                result = admin_adjust_user_credit(
                    int(admin_credit_match.group(1)), amount_cents, data.get("note", "")
                )
            except AdminError as exc:
                self.send_json(400, {"error": str(exc)})
                return
            except UserNotFoundError as exc:
                self.send_json(404, {"error": str(exc)})
                return
            except sqlite3.Error:
                logging.exception("Could not adjust user credit")
                self.send_json(500, {"error": "Could not adjust user credit."})
                return
            self.send_json(200, result)
            return
        admin_refund_match = re.fullmatch(r"/api/admin/bookings/([1-9]\d*)/refund", request_path)
        if admin_refund_match:
            admin_user = self.require_admin()
            if not admin_user:
                return
            try:
                refund = admin_refund_booking(int(admin_refund_match.group(1)))
            except BookingNotFoundError as exc:
                self.send_json(404, {"error": str(exc)})
                return
            except sqlite3.Error:
                logging.exception("Could not refund booking from admin")
                self.send_json(500, {"error": "Could not process this refund."})
                return
            self.send_json(200, refund)
            return
        admin_ticket_match = re.fullmatch(r"/api/admin/tickets/([1-9]\d*)/status", request_path)
        if admin_ticket_match:
            admin_user = self.require_admin()
            if not admin_user:
                return
            data = self.read_json_body()
            if data is None:
                return
            try:
                result = admin_update_ticket_status(
                    int(admin_ticket_match.group(1)), data.get("status")
                )
            except AdminError as exc:
                self.send_json(400, {"error": str(exc)})
                return
            except TicketNotFoundError as exc:
                self.send_json(404, {"error": str(exc)})
                return
            except sqlite3.Error:
                logging.exception("Could not update ticket status")
                self.send_json(500, {"error": "Could not update ticket status."})
                return
            self.send_json(200, result)
            return
        if request_path not in ("/api/register", "/api/login", "/api/cart", "/api/password-reset/request", "/api/password-reset/confirm"):
            self.send_json(404, {"error": "Not found."})
            return
        cart_user = None
        if request_path == "/api/cart":
            cart_user = get_session_user(self.session_token())
            if not cart_user:
                self.send_json(401, {"error": "Please sign in to add bookings to your cart."})
                return
        if not self.headers.get("Content-Type", "").lower().startswith("application/json"):
            message = (
                "Send sign-in details as JSON."
                if request_path == "/api/login"
                else "Send booking details as JSON."
                if request_path == "/api/cart"
                else "Send registration details as JSON."
                if request_path == "/api/register"
                else "Send password reset details as JSON."
            )
            self.send_json(415, {"error": message})
            return
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            content_length = 0
        if content_length <= 0 or content_length > MAX_REQUEST_BYTES:
            message = (
                "The sign-in request is empty or too large."
                if request_path == "/api/login"
                else "The booking request is empty or too large."
                if request_path == "/api/cart"
                else "The registration request is empty or too large."
                if request_path == "/api/register"
                else "The password reset request is empty or too large."
            )
            self.send_json(413, {"error": message})
            return
        try:
            data = json.loads(self.rfile.read(content_length).decode("utf-8"))
            if request_path == "/api/login":
                result = create_session(data)
                self.send_json_with_session(result)
                return
            if request_path == "/api/cart":
                booking_type, details = validate_cart_item(data)
                item = add_booking_cart_item(cart_user[0], booking_type, details)
                count = len(get_booking_cart(cart_user[0]))
                self.send_json(201, {"item": item, "count": count})
                return
            if not isinstance(data, dict):
                raise RegistrationError("Please submit valid registration details.")
            if "verificationCode" not in data and not registration_request_allowed(self.client_address[0]):
                self.send_json(429, {"error": "Too many code requests. Please try again later."})
                return
            result = create_registration(data)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self.send_json(400, {"error": "Please submit valid registration details."})
            return
        except RegistrationError as exc:
            self.send_json(400, {"error": str(exc)})
            return
        except SignInError as exc:
            self.send_json(401, {"error": str(exc)})
            return
        except CartError as exc:
            self.send_json(400, {"error": str(exc)})
            return
        except EmailConfigurationError as exc:
            self.send_json(503, {"error": str(exc)})
            return
        except sqlite3.Error:
            logging.exception("Database operation failed")
            message = (
                "We could not update your cart. Please try again."
                if request_path == "/api/cart"
                else "We could not process the registration. Please try again later."
            )
            self.send_json(500, {"error": message})
            return
        status_code = 200 if result["stage"] == "verified" else 202
        self.send_json(status_code, result)

    def send_json_with_session(self, result):
        is_admin = result.get("role") == "admin"
        body = json.dumps({
            "fullName": result["fullName"],
            "email": result["email"],
            "role": result["role"],
            "isAdmin": is_admin,
            "redirectTo": "admin.html" if is_admin else "user_menu.html",
        }).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Set-Cookie",
            "dreamland_session={}; Path=/; HttpOnly; SameSite=Lax; Max-Age={}".format(
                result["token"], SESSION_LIFETIME_SECONDS
            ),
        )
        self.end_headers()
        self.wfile.write(body)

    def do_DELETE(self):
        request_path = urlsplit(self.path).path
        match = re.fullmatch(r"/api/cart/([1-9]\d*)", request_path)
        if not match:
            self.send_json(404, {"error": "Not found."})
            return
        user = get_session_user(self.session_token())
        if not user:
            self.send_json(401, {"error": "Please sign in to update your cart."})
            return
        try:
            removed = remove_booking_cart_item(user[0], int(match.group(1)))
            if not removed:
                self.send_json(404, {"error": "That cart item was not found."})
                return
            count = len(get_booking_cart(user[0]))
        except sqlite3.Error:
            logging.exception("Could not remove booking cart item")
            self.send_json(500, {"error": "We could not update your cart. Please try again."})
            return
        self.send_json(200, {"count": count})


def main():
    initialize_database()
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), RequestHandler)
    logging.info("Dreamland web server listening on http://%s:%s", host, port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logging.info("Shutting down Dreamland web server")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
