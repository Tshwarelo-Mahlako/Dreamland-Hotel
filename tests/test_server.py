import hashlib
import json
import os
import tempfile
import unittest
from contextlib import closing
from datetime import date, timedelta
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

import server


class RegistrationVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_database_path = server.DATABASE_PATH
        server.DATABASE_PATH = Path(self.temp_dir.name) / "users.db"
        self.environment = patch.dict(os.environ, {
            "SMTP_HOST": "smtp.example.test",
            "SMTP_PORT": "587",
            "SMTP_FROM": "no-reply@example.test",
            "SMTP_USERNAME": "",
            "SMTP_PASSWORD": "",
            "SMTP_USER": "",
            "SMTP_PASS": "",
            "SMTP_USE_SSL": "false",
        })
        self.environment.start()
        server.initialize_database()
        with server._rate_lock:
            server._registration_requests.clear()

    def tearDown(self):
        server.DATABASE_PATH = self.original_database_path
        self.environment.stop()
        self.temp_dir.cleanup()

    def registration_data(self):
        return {
            "fullName": "Test Guest",
            "email": "guest@example.test",
            "phone": "011-222 3333",
            "password": "valid-password",
        }

    def register_and_capture_code(self):
        with patch.object(server, "send_verification_email") as send_email:
            result = server.create_registration(self.registration_data())
        return result, send_email.call_args.args[2]

    def test_code_is_random_five_character_uppercase_alphanumeric(self):
        for _ in range(20):
            self.assertRegex(server.generate_verification_code(), r"^[A-Z0-9]{5}$")

    def test_verification_email_contains_the_code_and_expiry(self):
        code = "A1B2C"
        with patch("server.smtplib.SMTP") as smtp_factory:
            smtp = smtp_factory.return_value
            server.send_verification_email("guest@example.test", "Test Guest", code)

        smtp.starttls.assert_called_once()
        message = smtp.send_message.call_args.args[0]
        self.assertEqual(message["To"], "guest@example.test")
        self.assertEqual(message["From"], "no-reply@example.test")
        self.assertIn(code, message.get_content())
        self.assertIn("expires in 10 minutes", message.get_content())

    def test_booking_payment_sends_two_confirmation_emails(self):
        details = {
            "hotelName": "Washington & AM",
            "hotelRoom": "deluxe",
            "hotelGuests": "2",
            "hotelPeriod": "night",
            "hotelDate": "2026-12-25",
        }
        with patch("server.smtplib.SMTP") as smtp_factory:
            smtp = smtp_factory.return_value
            server.send_booking_payment_emails(
                "buyer@example.test",
                details,
                "H48PUVGBJS",
            )

        self.assertEqual(smtp.send_message.call_count, 2)
        first_email, second_email = [
            call.args[0] for call in smtp.send_message.call_args_list
        ]
        self.assertEqual(first_email["To"], "buyer@example.test")
        self.assertIn(
            "Washington & AM here is the confirmation for your Dreamland Hotel Booking. "
            "Your reference is H48PUVGBJS.",
            first_email.get_content(),
        )
        self.assertEqual(second_email["To"], "buyer@example.test")
        plain_content = second_email.get_body(preferencelist=("plain",)).get_content()
        html_content = second_email.get_body(preferencelist=("html",)).get_content()
        self.assertIn("WELCOME TO DREAMLAND HOTEL", plain_content)
        self.assertIn("Deluxe [Night]", plain_content)
        self.assertIn("Date: 25 December 2026", plain_content)
        self.assertIn("Ticket ID: H48PUVGBJS", plain_content)
        self.assertNotIn("------", plain_content)
        self.assertIn('<table role="presentation"', html_content)
        self.assertIn("Washington &amp; AM", html_content)
        self.assertIn("Deluxe [Night]", html_content)
        self.assertIn("Date", html_content)
        self.assertIn("25 December 2026", html_content)

    def test_form_submission_retains_data_and_activates_only_after_valid_code(self):
        result, code = self.register_and_capture_code()
        self.assertEqual(result["stage"], "code_sent")
        self.assertRegex(code, r"^[A-Z0-9]{5}$")

        with closing(server.connect_database()) as connection:
            user = connection.execute(
                "SELECT is_active, password_hash FROM users WHERE email = ?",
                ("guest@example.test",),
            ).fetchone()
            stored_code_hash = connection.execute(
                "SELECT token_hash FROM email_verification_tokens WHERE user_id = "
                "(SELECT id FROM users WHERE email = ?)",
                ("guest@example.test",),
            ).fetchone()[0]
        self.assertEqual(user[0], 0)
        self.assertTrue(user[1].startswith("scrypt$"))
        self.assertTrue(server.password_matches("valid-password", user[1]))
        self.assertEqual(stored_code_hash, hashlib.sha256(code.encode("ascii")).hexdigest())

        result = server.create_registration(dict(self.registration_data(), verificationCode=code))
        self.assertEqual(result["stage"], "verified")
        with closing(server.connect_database()) as connection:
            is_active = connection.execute(
                "SELECT is_active FROM users WHERE email = ?",
                ("guest@example.test",),
            ).fetchone()[0]
        self.assertEqual(is_active, 1)

    def test_expired_code_is_rejected_and_can_be_resent(self):
        with patch.object(server, "generate_verification_code", side_effect=["A1B2C", "D3E4F"]):
            with patch.object(server, "send_verification_email") as send_email:
                server.create_registration(self.registration_data())
                expired_code = send_email.call_args.args[2]
                with closing(server.connect_database()) as connection:
                    with connection:
                        connection.execute(
                            "UPDATE email_verification_tokens "
                            "SET expires_at = 0, created_at = datetime('now', '-2 minutes')"
                        )

                with self.assertRaisesRegex(server.RegistrationError, "expired"):
                    server.create_registration(
                        dict(self.registration_data(), verificationCode=expired_code)
                    )
                result = server.create_registration(self.registration_data())
                replacement_code = send_email.call_args.args[2]

        self.assertEqual(result["stage"], "code_sent")
        self.assertEqual(replacement_code, "D3E4F")
        result = server.create_registration(
            dict(self.registration_data(), verificationCode=replacement_code)
        )
        self.assertEqual(result["stage"], "verified")

    def test_wrong_code_is_limited_to_five_attempts(self):
        _, code = self.register_and_capture_code()
        wrong_code = "ZZZZZ" if code != "ZZZZZ" else "YYYYY"
        for attempt in range(server.MAX_CODE_ATTEMPTS):
            with self.assertRaises(server.RegistrationError):
                server.create_registration(
                    dict(self.registration_data(), verificationCode=wrong_code)
                )

        with closing(server.connect_database()) as connection:
            token_count = connection.execute(
                "SELECT COUNT(*) FROM email_verification_tokens"
            ).fetchone()[0]
        self.assertEqual(token_count, 0)
        with self.assertRaisesRegex(server.RegistrationError, "missing or expired"):
            server.create_registration(dict(self.registration_data(), verificationCode=code))

    def test_existing_link_tokens_are_migrated_to_code_attempts(self):
        with closing(server.connect_database()) as connection:
            with connection:
                connection.execute("DROP TABLE email_verification_tokens")
                connection.execute(
                    "CREATE TABLE email_verification_tokens ("
                    "user_id INTEGER PRIMARY KEY, token_hash TEXT NOT NULL UNIQUE, "
                    "expires_at INTEGER NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now')))"
                )
                connection.execute(
                    "INSERT INTO email_verification_tokens (user_id, token_hash, expires_at) "
                    "VALUES (1, 'old-link-hash', 9999999999)"
                )

        server.initialize_database()

        with closing(server.connect_database()) as connection:
            columns = {
                row[1] for row in connection.execute("PRAGMA table_info(email_verification_tokens)")
            }
            token_count = connection.execute(
                "SELECT COUNT(*) FROM email_verification_tokens"
            ).fetchone()[0]
        self.assertIn("attempts", columns)
        self.assertEqual(token_count, 0)

    def test_existing_users_receive_credit_balance_during_migration(self):
        legacy_path = Path(self.temp_dir.name) / "legacy-users.db"
        previous_path = server.DATABASE_PATH
        server.DATABASE_PATH = legacy_path
        try:
            with closing(server.connect_database()) as connection:
                with connection:
                    connection.execute(
                        "CREATE TABLE users ("
                        "id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL, "
                        "email TEXT NOT NULL UNIQUE, phone TEXT, password_hash TEXT NOT NULL, "
                        "role TEXT NOT NULL DEFAULT 'user', is_active INTEGER NOT NULL DEFAULT 1, "
                        "created_at TEXT NOT NULL DEFAULT (datetime('now')), "
                        "updated_at TEXT NOT NULL DEFAULT (datetime('now')))"
                    )
                    connection.execute(
                        "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
                        ("Legacy Guest", "legacy@example.test", "existing-hash"),
                    )

            server.initialize_database()

            with closing(server.connect_database()) as connection:
                balance = connection.execute(
                    "SELECT credit_balance_cents FROM users WHERE email = ?",
                    ("legacy@example.test",),
                ).fetchone()[0]
            self.assertEqual(balance, 500000)
        finally:
            server.DATABASE_PATH = previous_path

    def test_booking_without_configured_price_cannot_be_paid(self):
        with closing(server.connect_database()) as connection:
            with connection:
                cursor = connection.execute(
                    "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
                    ("Test Guest", "guest@example.test", "existing-hash"),
                )
                user_id = cursor.lastrowid

        booking_type, details = server.validate_cart_item({
            "bookingType": "resort",
            "details": {
                "resortName": "Test Guest",
                "resortPhone": "011-222 3333",
                "resortCheckIn": "2027-01-10",
                "resortCheckOut": "2027-01-11",
                "resortGuests": "1-2",
                "resortPackage": "overnight",
            },
        })
        item = server.add_booking_cart_item(user_id, booking_type, details)

        with patch.object(server, "calculate_booking_total_cents", return_value=None):
            with self.assertRaisesRegex(server.CartError, "does not have a confirmed price"):
                server.pay_booking_cart_item(user_id, item["id"])

        self.assertEqual(server.get_credit_balance(user_id), 500000)
        self.assertEqual(len(server.get_booking_cart(user_id)), 1)

    def test_hotel_date_minimums_follow_selected_period(self):
        today = date.today()
        tomorrow = today + timedelta(days=1)
        details = {
            "hotelName": "Test Guest",
            "hotelPhone": "011-222 3333",
            "hotelGuests": "1",
            "hotelRoom": "standard",
        }

        with self.assertRaisesRegex(server.CartError, "Choose a booking date"):
            server.validate_cart_item({
                "bookingType": "hotel",
                "details": dict(
                    details,
                    hotelPeriod="night",
                    hotelDate=(today - timedelta(days=1)).isoformat(),
                ),
            })
        _, night_today = server.validate_cart_item({
            "bookingType": "hotel",
            "details": dict(details, hotelPeriod="night", hotelDate=today.isoformat()),
        })
        self.assertEqual(night_today["hotelDate"], today.isoformat())

        with self.assertRaisesRegex(server.CartError, "Choose a booking date"):
            server.validate_cart_item({
                "bookingType": "hotel",
                "details": dict(details, hotelPeriod="day", hotelDate=today.isoformat()),
            })
        _, day_tomorrow = server.validate_cart_item({
            "bookingType": "hotel",
            "details": dict(details, hotelPeriod="day", hotelDate=tomorrow.isoformat()),
        })
        self.assertEqual(day_tomorrow["hotelDate"], tomorrow.isoformat())

        with self.assertRaisesRegex(server.CartError, "Choose a booking date"):
            server.validate_cart_item({
                "bookingType": "hotel",
                "details": dict(
                    details,
                    hotelPeriod="full-day",
                    hotelCheckIn=today.isoformat(),
                    hotelCheckOut=tomorrow.isoformat(),
                ),
            })
        _, full_day_tomorrow = server.validate_cart_item({
            "bookingType": "hotel",
            "details": dict(
                details,
                hotelPeriod="full-day",
                hotelCheckIn=tomorrow.isoformat(),
                hotelCheckOut=tomorrow.isoformat(),
            ),
        })
        self.assertEqual(full_day_tomorrow["hotelCheckIn"], tomorrow.isoformat())

    def test_existing_cart_item_without_booking_reference_can_be_paid(self):
        with closing(server.connect_database()) as connection:
            with connection:
                cursor = connection.execute(
                    "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
                    ("Test Guest", "guest@example.test", "existing-hash"),
                )
                user_id = cursor.lastrowid

        details = {
            "hotelName": "Test Guest",
            "hotelPhone": "011-222 3333",
            "hotelGuests": "1",
            "hotelPeriod": "night",
            "hotelRoom": "standard",
        }
        item = server.add_booking_cart_item(user_id, "hotel", details)
        details_without_reference = dict(item["details"])
        details_without_reference.pop("bookingReference")
        with closing(server.connect_database()) as connection:
            with connection:
                connection.execute(
                    "UPDATE booking_cart_items SET details_json = ? WHERE id = ?",
                    (json.dumps(details_without_reference), item["id"]),
                )

        payment = server.pay_booking_cart_item(user_id, item["id"])

        self.assertRegex(payment["bookingReference"], r"^H[A-Z0-9]{9}$")
        self.assertEqual(payment["amountCents"], 65000)
        self.assertEqual(payment["creditBalanceCents"], 435000)
        with closing(server.connect_database()) as connection:
            stored_reference = connection.execute(
                "SELECT booking_reference FROM credit_payments WHERE user_id = ?",
                (user_id,),
            ).fetchone()[0]
        self.assertEqual(stored_reference, payment["bookingReference"])

    def test_failed_email_delivery_removes_unverified_account(self):
        with patch.object(server, "send_verification_email", side_effect=OSError("SMTP unavailable")):
            with self.assertLogs(level="ERROR"):
                with self.assertRaises(server.EmailConfigurationError):
                    server.create_registration(self.registration_data())

        with closing(server.connect_database()) as connection:
            count = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        self.assertEqual(count, 0)

    def test_registration_endpoint_verifies_code_and_limits_public_files(self):
        http_server = ThreadingHTTPServer(("127.0.0.1", 0), server.RequestHandler)
        worker = Thread(target=http_server.serve_forever)
        worker.start()
        base_url = "http://127.0.0.1:{}".format(http_server.server_port)
        try:
            with urlopen(base_url + "/") as response:
                self.assertIn(b"Dreamland", response.read())

            request = Request(
                base_url + "/api/register",
                data=json.dumps(self.registration_data()).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with patch.object(server, "send_verification_email") as send_email:
                with urlopen(request) as response:
                    self.assertEqual(response.status, 202)
                    result = json.loads(response.read())
                self.assertEqual(result["stage"], "code_sent")

                verification_data = dict(
                    self.registration_data(),
                    verificationCode=send_email.call_args.args[2],
                )
                verify_request = Request(
                    base_url + "/api/register",
                    data=json.dumps(verification_data).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen(verify_request) as response:
                    self.assertEqual(response.status, 200)
                    verified_result = json.loads(response.read())
            self.assertEqual(verified_result["stage"], "verified")

            try:
                urlopen(base_url + "/database/users.db")
            except HTTPError as error:
                self.assertEqual(error.code, 404)
                error.close()
            else:
                self.fail("The server unexpectedly served the private database path.")
        finally:
            http_server.shutdown()
            http_server.server_close()
            worker.join()

    def test_sign_in_opens_protected_user_menu_and_sign_out_clears_session(self):
        password_hash = server.hash_password("valid-password")
        with closing(server.connect_database()) as connection:
            with connection:
                connection.execute(
                    "INSERT INTO users (full_name, email, password_hash, is_active) "
                    "VALUES (?, ?, ?, 1)",
                    ("Test Guest", "guest@example.test", password_hash),
                )

        http_server = ThreadingHTTPServer(("127.0.0.1", 0), server.RequestHandler)
        worker = Thread(target=http_server.serve_forever)
        worker.start()
        base_url = "http://127.0.0.1:{}".format(http_server.server_port)
        try:
            request = Request(
                base_url + "/api/login",
                data=json.dumps({
                    "email": "guest@example.test",
                    "password": "valid-password",
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(request) as response:
                self.assertEqual(response.status, 200)
                self.assertIn("HttpOnly", response.headers["Set-Cookie"])
                cookie = response.headers["Set-Cookie"].split(";", 1)[0]

            menu_request = Request(base_url + "/user_menu.html", headers={"Cookie": cookie})
            with urlopen(menu_request) as response:
                self.assertIn(b"My Account", response.read())

            session_request = Request(base_url + "/api/session", headers={"Cookie": cookie})
            with urlopen(session_request) as response:
                self.assertEqual(json.loads(response.read())["email"], "guest@example.test")

            logout_request = Request(base_url + "/api/logout", data=b"", method="POST", headers={"Cookie": cookie})
            with urlopen(logout_request) as response:
                self.assertEqual(response.status, 204)

            with urlopen(Request(base_url + "/user_menu.html", headers={"Cookie": cookie})) as response:
                self.assertEqual(response.geturl(), base_url + "/")
        finally:
            http_server.shutdown()
            http_server.server_close()
            worker.join()

    def test_booking_cart_requires_sign_in_and_supports_add_list_payment_and_remove(self):
        password_hash = server.hash_password("valid-password")
        with closing(server.connect_database()) as connection:
            with connection:
                connection.execute(
                    "INSERT INTO users (full_name, email, password_hash, is_active) "
                    "VALUES (?, ?, ?, 1)",
                    ("Test Guest", "guest@example.test", password_hash),
                )

        http_server = ThreadingHTTPServer(("127.0.0.1", 0), server.RequestHandler)
        worker = Thread(target=http_server.serve_forever)
        worker.start()
        base_url = "http://127.0.0.1:{}".format(http_server.server_port)
        booking = {
            "bookingType": "hotel",
            "details": {
                "hotelName": "Test Guest",
                "hotelPhone": "011-222 3333",
                "hotelGuests": "2",
                "hotelPeriod": "night",
                "hotelRoom": "deluxe",
                "hotelDate": "2027-01-10",
                "hotelNotes": "",
            },
        }
        try:
            with self.assertRaises(HTTPError) as unauthenticated_credit:
                urlopen(base_url + "/api/credit")
            self.assertEqual(unauthenticated_credit.exception.code, 401)
            unauthenticated_credit.exception.close()

            request = Request(
                base_url + "/api/cart",
                data=json.dumps(booking).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(HTTPError) as unauthenticated:
                urlopen(request)
            self.assertEqual(unauthenticated.exception.code, 401)
            unauthenticated.exception.close()

            login_request = Request(
                base_url + "/api/login",
                data=json.dumps({
                    "email": "guest@example.test",
                    "password": "valid-password",
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(login_request) as response:
                cookie = response.headers["Set-Cookie"].split(";", 1)[0]

            credit_request = Request(base_url + "/api/credit", headers={"Cookie": cookie})
            with urlopen(credit_request) as response:
                self.assertEqual(
                    json.loads(response.read())["creditBalanceCents"],
                    500000,
                )

            cart_request = Request(
                base_url + "/api/cart",
                data=json.dumps(booking).encode("utf-8"),
                headers={"Content-Type": "application/json", "Cookie": cookie},
                method="POST",
            )
            with urlopen(cart_request) as response:
                self.assertEqual(response.status, 201)
                added = json.loads(response.read())
            self.assertEqual(added["count"], 1)
            self.assertEqual(added["item"]["bookingType"], "hotel")
            reference = added["item"]["details"]["bookingReference"]
            self.assertRegex(reference, r"^H[A-Z0-9]{9}$")
            self.assertEqual(added["item"]["details"]["hotelPricePerPerson"], "ZAR 900,00 per person/12-hour night")
            self.assertEqual(added["item"]["details"]["hotelPricePeriod"], "Night")
            self.assertEqual(added["item"]["details"]["hotelPriceDuration"], "1 night")
            self.assertEqual(added["item"]["details"]["hotelGroupDiscount"], "20%")
            self.assertEqual(added["item"]["details"]["hotelPriceTotal"], "ZAR 1 440,00")

            cart_request = Request(base_url + "/api/cart", headers={"Cookie": cookie})
            with urlopen(cart_request) as response:
                saved = json.loads(response.read())
            self.assertEqual(saved["count"], 1)
            self.assertEqual(saved["items"][0]["details"]["hotelRoom"], "deluxe")
            self.assertEqual(saved["items"][0]["details"]["bookingReference"], reference)
            self.assertEqual(saved["items"][0]["details"]["hotelDate"], "2027-01-10")

            pay_request = Request(
                base_url + "/api/cart/{}/pay".format(added["item"]["id"]),
                data=b"",
                headers={"Cookie": cookie},
                method="POST",
            )
            with patch.object(server, "send_booking_payment_emails") as send_emails:
                with urlopen(pay_request) as response:
                    payment = json.loads(response.read())
            send_emails.assert_called_once()
            self.assertEqual(send_emails.call_args.args[0], "guest@example.test")
            self.assertEqual(send_emails.call_args.args[2], reference)
            self.assertTrue(payment["emailSent"])
            self.assertEqual(payment["bookingReference"], reference)
            self.assertEqual(payment["amountCents"], 144000)
            self.assertEqual(payment["creditBalanceCents"], 356000)

            duplicate_pay_request = Request(
                base_url + "/api/cart/{}/pay".format(added["item"]["id"]),
                data=b"",
                headers={"Cookie": cookie},
                method="POST",
            )
            with self.assertRaises(HTTPError) as duplicate_payment:
                urlopen(duplicate_pay_request)
            self.assertEqual(duplicate_payment.exception.code, 404)
            duplicate_payment.exception.close()

            with closing(server.connect_database()) as connection:
                stored_payment = connection.execute(
                    "SELECT amount_cents, booking_reference FROM credit_payments WHERE user_id = ?",
                    (1,),
                ).fetchone()
                remaining_balance = connection.execute(
                    "SELECT credit_balance_cents FROM users WHERE id = ?",
                    (1,),
                ).fetchone()[0]
            self.assertEqual(stored_payment, (144000, reference))
            self.assertEqual(remaining_balance, 356000)

            day_booking = dict(booking["details"])
            day_booking["hotelCheckIn"] = "2027-01-10"
            day_booking["hotelCheckOut"] = day_booking["hotelCheckIn"]
            day_booking["hotelPeriod"] = "full-day"
            _, validated_day_booking = server.validate_cart_item({
                "bookingType": "hotel",
                "details": day_booking,
            })
            self.assertEqual(
                server.calculate_hotel_price(validated_day_booking),
                {
                    "hotelPricePerPerson": "ZAR 1 350,00 per person/full day",
                    "hotelPricePeriod": "Full Day",
                    "hotelPriceDuration": "1 full day",
                    "hotelGroupDiscount": "20%",
                    "hotelPriceTotal": "ZAR 2 160,00",
                },
            )
            with self.assertRaisesRegex(server.CartError, "date for this Day or Night booking"):
                server.validate_cart_item({
                    "bookingType": "hotel",
                    "details": dict(booking["details"], hotelDate=""),
                })
            with self.assertRaisesRegex(server.CartError, "date for this Day or Night booking"):
                server.validate_cart_item({
                    "bookingType": "hotel",
                    "details": dict(
                        booking["details"],
                        hotelPeriod="day",
                        hotelDate="",
                    ),
                })
            with self.assertRaisesRegex(server.CartError, "Check-out date must be on or after check-in"):
                server.validate_cart_item({
                    "bookingType": "hotel",
                    "details": dict(day_booking, hotelCheckOut="2027-01-09"),
                })
            one_night_price = server.calculate_hotel_price({
                "hotelRoom": "deluxe",
                "hotelGuests": "2",
                "hotelPeriod": "night",
                "hotelDate": "2027-01-10",
            })
            self.assertEqual(one_night_price["hotelPriceDuration"], "1 night")
            self.assertEqual(one_night_price["hotelPriceTotal"], "ZAR 1 440,00")
            one_day_booking_type, one_day_booking = server.validate_cart_item({
                "bookingType": "hotel",
                "details": dict(
                    booking["details"],
                    hotelPeriod="day",
                    hotelDate="2027-01-10",
                ),
            })
            self.assertEqual(one_day_booking_type, "hotel")
            one_day_price = server.calculate_hotel_price(one_day_booking)
            self.assertEqual(one_day_price["hotelPriceDuration"], "1 day")
            self.assertEqual(one_day_price["hotelPriceTotal"], "ZAR 1 440,00")
            with self.assertRaises(server.CartError):
                server.validate_cart_item({
                    "bookingType": "hotel",
                    "details": dict(day_booking, hotelCheckIn="", hotelCheckOut=""),
                })
            discount_cases = {
                1: ("0%", "ZAR 650,00"),
                2: ("20%", "ZAR 1 040,00"),
                3: ("30%", "ZAR 1 365,00"),
                4: ("30%", "ZAR 1 820,00"),
                5: ("45%", "ZAR 1 787,50"),
                6: ("45%", "ZAR 2 145,00"),
            }
            for guests, expected in discount_cases.items():
                price = server.calculate_hotel_price({
                    "hotelRoom": "standard",
                    "hotelGuests": str(guests),
                    "hotelPeriod": "day",
                    "hotelCheckIn": "2027-01-10",
                    "hotelCheckOut": "2027-01-10",
                })
                self.assertEqual(price["hotelGroupDiscount"], expected[0])
                self.assertEqual(price["hotelPriceTotal"], expected[1])

            for booking_type, prefix in server.BOOKING_REFERENCE_PREFIXES.items():
                self.assertRegex(server.generate_booking_reference(booking_type), r"^{}[A-Z0-9]{{9}}$".format(prefix))

            expensive_booking = {
                "bookingType": "hotel",
                "details": dict(
                    booking["details"],
                    hotelGuests="6",
                    hotelPeriod="full-day",
                    hotelRoom="suite",
                    hotelCheckIn="2027-01-10",
                    hotelCheckOut="2027-01-10",
                ),
            }
            expensive_request = Request(
                base_url + "/api/cart",
                data=json.dumps(expensive_booking).encode("utf-8"),
                headers={"Content-Type": "application/json", "Cookie": cookie},
                method="POST",
            )
            with urlopen(expensive_request) as response:
                expensive_item = json.loads(response.read())["item"]

            insufficient_request = Request(
                base_url + "/api/cart/{}/pay".format(expensive_item["id"]),
                data=b"",
                headers={"Cookie": cookie},
                method="POST",
            )
            with self.assertRaises(HTTPError) as insufficient_payment:
                urlopen(insufficient_request)
            self.assertEqual(insufficient_payment.exception.code, 402)
            self.assertIn("Insufficient My Credit", insufficient_payment.exception.read().decode("utf-8"))
            insufficient_payment.exception.close()

            remove_request = Request(
                base_url + "/api/cart/{}".format(expensive_item["id"]),
                headers={"Cookie": cookie},
                method="DELETE",
            )
            with urlopen(remove_request) as response:
                self.assertEqual(json.loads(response.read())["count"], 0)
            self.assertEqual(server.get_credit_balance(1), 356000)
        finally:
            http_server.shutdown()
            http_server.server_close()
            worker.join()

    def test_recent_booked_tickets_endpoint_and_drawer_script(self):
        password_hash = server.hash_password("valid-password")
        with closing(server.connect_database()) as connection:
            with connection:
                user_one = connection.execute(
                    "INSERT INTO users (full_name, email, password_hash, is_active) "
                    "VALUES (?, ?, ?, 1)",
                    ("Guest One", "guest1@example.test", password_hash),
                ).lastrowid
                user_two = connection.execute(
                    "INSERT INTO users (full_name, email, password_hash, is_active) "
                    "VALUES (?, ?, ?, 1)",
                    ("Guest Two", "guest2@example.test", password_hash),
                ).lastrowid

        first_item = server.add_booking_cart_item(user_one, "hotel", {
            "hotelName": "Guest One",
            "hotelPhone": "011-222 3333",
            "hotelGuests": "1",
            "hotelPeriod": "day",
            "hotelRoom": "standard",
            "hotelDate": "2027-01-12",
        })
        second_item = server.add_booking_cart_item(user_one, "hotel", {
            "hotelName": "Guest One",
            "hotelPhone": "011-222 3333",
            "hotelGuests": "2",
            "hotelPeriod": "night",
            "hotelRoom": "deluxe",
            "hotelDate": "2027-01-15",
        })
        other_item = server.add_booking_cart_item(user_two, "hotel", {
            "hotelName": "Guest Two",
            "hotelPhone": "011-999 8888",
            "hotelGuests": "1",
            "hotelPeriod": "night",
            "hotelRoom": "suite",
            "hotelDate": "2027-01-20",
        })
        first_payment = server.pay_booking_cart_item(user_one, first_item["id"])
        second_payment = server.pay_booking_cart_item(user_one, second_item["id"])
        server.pay_booking_cart_item(user_two, other_item["id"])

        http_server = ThreadingHTTPServer(("127.0.0.1", 0), server.RequestHandler)
        worker = Thread(target=http_server.serve_forever)
        worker.start()
        base_url = "http://127.0.0.1:{}".format(http_server.server_port)
        try:
            with self.assertRaises(HTTPError) as unauthenticated:
                urlopen(base_url + "/api/bookings")
            self.assertEqual(unauthenticated.exception.code, 401)
            unauthenticated.exception.close()

            with urlopen(base_url + "/bookings-drawer.js") as response:
                self.assertEqual(response.status, 200)
                self.assertIn(b"bookingsOverlay", response.read())

            with urlopen(base_url + "/kyliee.js") as response:
                self.assertEqual(response.status, 200)
                self.assertIn(b"KylieeConcierge", response.read())

            login_request = Request(
                base_url + "/api/login",
                data=json.dumps({
                    "email": "guest1@example.test",
                    "password": "valid-password",
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urlopen(login_request) as response:
                cookie = response.headers["Set-Cookie"].split(";", 1)[0]

            bookings_request = Request(base_url + "/api/bookings", headers={"Cookie": cookie})
            with urlopen(bookings_request) as response:
                self.assertEqual(response.status, 200)
                payload = json.loads(response.read())

            self.assertEqual(payload["count"], 2)
            tickets = payload["tickets"]
            self.assertEqual(
                [ticket["bookingReference"] for ticket in tickets],
                [second_payment["bookingReference"], first_payment["bookingReference"]],
            )
            self.assertEqual(tickets[0]["bookingType"], "hotel")
            self.assertEqual(tickets[0]["amountCents"], 144000)
            self.assertEqual(tickets[0]["details"]["hotelRoom"], "deluxe")
            self.assertTrue(tickets[0]["createdAt"])

            with self.assertRaises(HTTPError) as unauthenticated_refund:
                urlopen(Request(
                    base_url + "/api/bookings/{}/refund".format(tickets[0]["id"]),
                    data=b"",
                    method="POST",
                ))
            self.assertEqual(unauthenticated_refund.exception.code, 401)
            unauthenticated_refund.exception.close()

            other_ticket_id = server.get_booked_tickets(user_two)[0]["id"]
            with self.assertRaises(HTTPError) as foreign_refund:
                urlopen(Request(
                    base_url + "/api/bookings/{}/refund".format(other_ticket_id),
                    data=b"",
                    headers={"Cookie": cookie},
                    method="POST",
                ))
            self.assertEqual(foreign_refund.exception.code, 404)
            foreign_refund.exception.close()

            balance_before_refund = server.get_credit_balance(user_one)
            refund_request = Request(
                base_url + "/api/bookings/{}/refund".format(tickets[0]["id"]),
                data=b"",
                headers={"Cookie": cookie},
                method="POST",
            )
            with urlopen(refund_request) as response:
                self.assertEqual(response.status, 200)
                refund_payload = json.loads(response.read())

            self.assertEqual(refund_payload["bookingReference"], second_payment["bookingReference"])
            self.assertEqual(refund_payload["refundedAmountCents"], 144000)
            self.assertEqual(refund_payload["creditBalanceCents"], balance_before_refund + 144000)
            self.assertEqual(server.get_credit_balance(user_one), balance_before_refund + 144000)

            with self.assertRaises(HTTPError) as duplicate_refund:
                urlopen(Request(
                    base_url + "/api/bookings/{}/refund".format(tickets[0]["id"]),
                    data=b"",
                    headers={"Cookie": cookie},
                    method="POST",
                ))
            self.assertEqual(duplicate_refund.exception.code, 404)
            duplicate_refund.exception.close()

            with urlopen(Request(base_url + "/api/bookings", headers={"Cookie": cookie})) as response:
                remaining = json.loads(response.read())
            self.assertEqual(remaining["count"], 1)
            self.assertEqual(
                [ticket["bookingReference"] for ticket in remaining["tickets"]],
                [first_payment["bookingReference"]],
            )
        finally:
            http_server.shutdown()
            http_server.server_close()
            worker.join()

    def test_resort_park_and_accommodation_bookings_can_be_added_paid_and_refunded(self):
        password_hash = server.hash_password("valid-password")
        with closing(server.connect_database()) as connection:
            with connection:
                connection.execute(
                    "INSERT INTO users (full_name, email, password_hash, is_active, credit_balance_cents) "
                    "VALUES (?, ?, ?, 1, 1000000)",
                    ("Test Guest", "guest@example.test", password_hash),
                )

        http_server = ThreadingHTTPServer(("127.0.0.1", 0), server.RequestHandler)
        worker = Thread(target=http_server.serve_forever)
        worker.start()
        base_url = "http://127.0.0.1:{}".format(http_server.server_port)
        bookings = [
            (
                {
                    "bookingType": "resort",
                    "details": {
                        "resortName": "Test Guest",
                        "resortPhone": "011-222 3333",
                        "resortCheckIn": "2027-01-10",
                        "resortCheckOut": "2027-01-12",
                        "resortGuests": "3-5",
                        "resortPackage": "day-tour",
                    },
                },
                "R",
                "resortPriceTotal",
                "ZAR 1 800,00",
                180000,
            ),
            (
                {
                    "bookingType": "park",
                    "details": {
                        "parkName": "Test Guest",
                        "parkPhone": "011-222 3333",
                        "parkVisitDate": "2027-01-15",
                        "parkVisitors": "6-15",
                        "parkPackage": "picnic",
                    },
                },
                "P",
                "parkPriceTotal",
                "ZAR 1 200,00",
                120000,
            ),
            (
                {
                    "bookingType": "accommodation",
                    "details": {
                        "accomName": "Test Guest",
                        "accomPhone": "011-222 3333",
                        "accomPeriod": "weekend",
                        "accomGuests": "3-4",
                        "accomType": "cottage",
                    },
                },
                "A",
                "accomPriceTotal",
                "ZAR 1 250,00",
                125000,
            ),
        ]
        try:
            with urlopen(Request(
                base_url + "/api/login",
                data=json.dumps({
                    "email": "guest@example.test",
                    "password": "valid-password",
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )) as response:
                cookie = response.headers["Set-Cookie"].split(";", 1)[0]

            expected_balance = 1000000
            paid_references = []
            for booking, prefix, total_key, expected_total_str, expected_cents in bookings:
                with urlopen(Request(
                    base_url + "/api/cart",
                    data=json.dumps(booking).encode("utf-8"),
                    headers={"Content-Type": "application/json", "Cookie": cookie},
                    method="POST",
                )) as response:
                    self.assertEqual(response.status, 201)
                    added = json.loads(response.read())["item"]

                self.assertRegex(added["details"]["bookingReference"], r"^{}[A-Z0-9]{{9}}$".format(prefix))
                self.assertEqual(added["details"][total_key], expected_total_str)

                with patch.object(server, "send_booking_payment_emails") as send_emails:
                    with urlopen(Request(
                        base_url + "/api/cart/{}/pay".format(added["id"]),
                        data=b"",
                        headers={"Cookie": cookie},
                        method="POST",
                    )) as response:
                        self.assertEqual(response.status, 200)
                        payment = json.loads(response.read())

                send_emails.assert_called_once()
                self.assertEqual(send_emails.call_args.args[3], booking["bookingType"])
                expected_balance -= expected_cents
                self.assertEqual(payment["amountCents"], expected_cents)
                self.assertEqual(payment["creditBalanceCents"], expected_balance)
                paid_references.append(payment["bookingReference"])

            with urlopen(Request(base_url + "/api/bookings", headers={"Cookie": cookie})) as response:
                booked = json.loads(response.read())
            self.assertEqual(booked["count"], 3)
            self.assertEqual(
                [ticket["bookingReference"] for ticket in booked["tickets"]],
                list(reversed(paid_references)),
            )

            with urlopen(Request(
                base_url + "/api/bookings/{}/refund".format(booked["tickets"][0]["id"]),
                data=b"",
                headers={"Cookie": cookie},
                method="POST",
            )) as response:
                refund = json.loads(response.read())
            self.assertEqual(refund["creditBalanceCents"], expected_balance + 125000)

            expected_period_prices = {
                "1-day": 55000,
                "weekend": 125000,
                "weekdays": 180000,
                "week": 200000,
                "2-weeks": 350000,
                "1-month": 500000,
                "3-month": 1200000,
                "6-month": 3000000,
                "1-year": 5000000,
            }
            for period_key, expected_cents in expected_period_prices.items():
                self.assertEqual(
                    server.calculate_booking_total_cents(
                        "accommodation",
                        {
                            "accomName": "Test Guest",
                            "accomPhone": "011-222 3333",
                            "accomPeriod": period_key,
                            "accomGuests": "9+",
                            "accomType": "villa",
                        },
                    ),
                    expected_cents,
                )

            with self.assertRaises(HTTPError) as invalid_period_ctx:
                urlopen(Request(
                    base_url + "/api/cart",
                    data=json.dumps({
                        "bookingType": "accommodation",
                        "details": {
                            "accomName": "Test Guest",
                            "accomPhone": "011-222 3333",
                            "accomPeriod": "invalid-period",
                            "accomGuests": "1-2",
                            "accomType": "cottage",
                        },
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json", "Cookie": cookie},
                    method="POST",
                ))
            self.assertEqual(invalid_period_ctx.exception.code, 400)
            invalid_period_ctx.exception.close()

            with urlopen(base_url + "/bookings.html") as response:
                bookings_html = response.read().decode("utf-8")
            self.assertIn('id="accomPeriod"', bookings_html)
            self.assertIn("-----Period-----", bookings_html)
            self.assertNotIn('id="accomCheckIn"', bookings_html)
            self.assertNotIn('id="accomCheckOut"', bookings_html)
        finally:
            http_server.shutdown()
            http_server.server_close()
            worker.join()


class AdminConsoleTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_database_path = server.DATABASE_PATH
        self.original_tickets_path = server.TICKETS_DATABASE_PATH
        server.DATABASE_PATH = Path(self.temp_dir.name) / "users.db"
        server.TICKETS_DATABASE_PATH = Path(self.temp_dir.name) / "tickets_db.db"
        server.initialize_database()
        server.initialize_tickets_database()

        with closing(server.connect_database()) as connection:
            with connection:
                connection.execute(
                    "INSERT INTO users (full_name, email, phone, password_hash, role, is_active, credit_balance_cents) "
                    "VALUES (?, ?, ?, ?, 'admin', 1, 500000)",
                    ("Admin User", "admin@example.test", "0110000000", server.hash_password("admin-pass-123")),
                )
                connection.execute(
                    "INSERT INTO users (full_name, email, phone, password_hash, role, is_active, credit_balance_cents) "
                    "VALUES (?, ?, ?, ?, 'user', 1, 500000)",
                    ("Regular Guest", "guest@example.test", "0111111111", server.hash_password("guest-pass-123")),
                )
                guest_id = connection.execute(
                    "SELECT id FROM users WHERE email = ?", ("guest@example.test",)
                ).fetchone()[0]
                connection.execute(
                    "INSERT INTO credit_payments (user_id, booking_reference, booking_type, details_json, amount_cents) "
                    "VALUES (?, ?, 'hotel', ?, ?)",
                    (
                        guest_id,
                        "H123456789",
                        json.dumps({"hotelRoom": "deluxe", "hotelGuests": "2", "hotelPeriod": "night", "hotelDate": "2026-12-25"}),
                        90000,
                    ),
                )

        with closing(server.connect_tickets_database()) as t_conn:
            with t_conn:
                t_conn.execute(
                    "INSERT INTO tickets (ticket_ref, full_name, email, phone, booking_type, guests, package_type, status) "
                    "VALUES ('TKT-2026-0001', 'Regular Guest', 'guest@example.test', '0111111111', 'resort', '4', 'day-tour', 'pending')"
                )

    def tearDown(self):
        server.DATABASE_PATH = self.original_database_path
        server.TICKETS_DATABASE_PATH = self.original_tickets_path
        self.temp_dir.cleanup()

    def login_cookie(self, base_url, email, password):
        with urlopen(Request(
            base_url + "/api/login",
            data=json.dumps({"email": email, "password": password}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )) as response:
            return response.headers["Set-Cookie"].split(";", 1)[0]

    def test_admin_page_and_endpoints_enforce_role_and_manage_records(self):
        http_server = ThreadingHTTPServer(("127.0.0.1", 0), server.RequestHandler)
        worker = Thread(target=http_server.serve_forever)
        worker.start()
        base_url = "http://127.0.0.1:{}".format(http_server.server_port)
        try:
            with urlopen(base_url + "/admin.html") as response:
                self.assertEqual(response.status, 200)
                self.assertTrue(response.url.endswith("/index.html"))

            with self.assertRaises(HTTPError) as unauth_ctx:
                urlopen(base_url + "/api/admin/overview")
            self.assertEqual(unauth_ctx.exception.code, 401)
            unauth_ctx.exception.close()

            guest_cookie = self.login_cookie(base_url, "guest@example.test", "guest-pass-123")
            with urlopen(Request(base_url + "/admin.html", headers={"Cookie": guest_cookie})) as response:
                self.assertEqual(response.status, 200)
                self.assertTrue(response.url.endswith("/user_menu.html"))

            with self.assertRaises(HTTPError) as forbidden_ctx:
                urlopen(Request(base_url + "/api/admin/overview", headers={"Cookie": guest_cookie}))
            self.assertEqual(forbidden_ctx.exception.code, 403)
            forbidden_ctx.exception.close()

            admin_cookie = self.login_cookie(base_url, "admin@example.test", "admin-pass-123")
            with urlopen(Request(base_url + "/admin.html", headers={"Cookie": admin_cookie})) as response:
                self.assertEqual(response.status, 200)
                self.assertTrue(response.url.endswith("/admin.html"))
                admin_html = response.read()
                self.assertIn(b"Resort Management Console", admin_html)
                self.assertIn(b"kylieeToggle", admin_html)
            with urlopen(Request(base_url + "/api/admin/overview", headers={"Cookie": admin_cookie})) as response:
                self.assertEqual(response.status, 200)
                overview = json.loads(response.read())

            self.assertEqual(overview["stats"]["totalUsers"], 2)
            self.assertEqual(overview["stats"]["totalBookings"], 1)
            self.assertEqual(overview["stats"]["totalRevenueCents"], 90000)
            self.assertEqual(overview["stats"]["pendingTickets"], 1)

            admin_user = next(u for u in overview["users"] if u["email"] == "admin@example.test")
            guest_user = next(u for u in overview["users"] if u["email"] == "guest@example.test")
            booking = overview["bookings"][0]
            ticket = overview["tickets"][0]

            # Self-disable blocked
            with self.assertRaises(HTTPError) as self_disable_ctx:
                urlopen(Request(
                    base_url + "/api/admin/users/{}/status".format(admin_user["id"]),
                    data=json.dumps({"isActive": False}).encode("utf-8"),
                    headers={"Content-Type": "application/json", "Cookie": admin_cookie},
                    method="POST",
                ))
            self.assertEqual(self_disable_ctx.exception.code, 400)
            self_disable_ctx.exception.close()

            # Credit guest
            with urlopen(Request(
                base_url + "/api/admin/users/{}/credit".format(guest_user["id"]),
                data=json.dumps({"amountCents": 25000, "note": "Welcome bonus"}).encode("utf-8"),
                headers={"Content-Type": "application/json", "Cookie": admin_cookie},
                method="POST",
            )) as response:
                credit_res = json.loads(response.read())
            self.assertEqual(credit_res["creditBalanceCents"], 525000)

            # Promote and disable guest
            with urlopen(Request(
                base_url + "/api/admin/users/{}/role".format(guest_user["id"]),
                data=json.dumps({"role": "admin"}).encode("utf-8"),
                headers={"Content-Type": "application/json", "Cookie": admin_cookie},
                method="POST",
            )) as response:
                self.assertEqual(json.loads(response.read())["role"], "admin")

            with urlopen(Request(
                base_url + "/api/admin/users/{}/status".format(guest_user["id"]),
                data=json.dumps({"isActive": False}).encode("utf-8"),
                headers={"Content-Type": "application/json", "Cookie": admin_cookie},
                method="POST",
            )) as response:
                self.assertFalse(json.loads(response.read())["isActive"])

            # Refund booking
            with urlopen(Request(
                base_url + "/api/admin/bookings/{}/refund".format(booking["id"]),
                data=b"",
                headers={"Cookie": admin_cookie},
                method="POST",
            )) as response:
                refund_res = json.loads(response.read())
            self.assertEqual(refund_res["creditBalanceCents"], 615000)

            # Update ticket status
            with urlopen(Request(
                base_url + "/api/admin/tickets/{}/status".format(ticket["id"]),
                data=json.dumps({"status": "confirmed"}).encode("utf-8"),
                headers={"Content-Type": "application/json", "Cookie": admin_cookie},
                method="POST",
            )) as response:
                self.assertEqual(json.loads(response.read())["status"], "confirmed")
        finally:
            http_server.shutdown()
            http_server.server_close()
            worker.join()

    def test_dreamland_domain_email_is_recognized_as_admin_and_directed_to_admin(self):
        with closing(server.connect_database()) as connection:
            with connection:
                connection.execute(
                    "INSERT INTO users (full_name, email, phone, password_hash, role, is_active, credit_balance_cents) "
                    "VALUES (?, ?, ?, ?, 'user', 1, 500000)",
                    ("Dreamland Staff", "staff@dreamland.com", "0112223333", server.hash_password("staff-pass-123")),
                )
                connection.execute(
                    "INSERT INTO users (full_name, email, phone, password_hash, role, is_active, credit_balance_cents) "
                    "VALUES (?, ?, ?, ?, 'user', 1, 500000)",
                    ("Lookalike", "staff@evil-dreamland.com", "0112224444", server.hash_password("other-pass-123")),
                )

        http_server = ThreadingHTTPServer(("127.0.0.1", 0), server.RequestHandler)
        worker = Thread(target=http_server.serve_forever)
        worker.start()
        base_url = "http://127.0.0.1:{}".format(http_server.server_port)
        try:
            with urlopen(Request(
                base_url + "/api/login",
                data=json.dumps({"email": "staff@dreamland.com", "password": "staff-pass-123"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )) as response:
                login_payload = json.loads(response.read())
                staff_cookie = response.headers["Set-Cookie"].split(";", 1)[0]

            self.assertTrue(login_payload["isAdmin"])
            self.assertEqual(login_payload["role"], "admin")
            self.assertEqual(login_payload["redirectTo"], "admin.html")

            with urlopen(Request(base_url + "/api/admin/overview", headers={"Cookie": staff_cookie})) as response:
                overview = json.loads(response.read())
            staff_row = next(u for u in overview["users"] if u["email"] == "staff@dreamland.com")
            self.assertEqual(staff_row["role"], "admin")

            with urlopen(Request(
                base_url + "/api/login",
                data=json.dumps({"email": "staff@evil-dreamland.com", "password": "other-pass-123"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )) as response:
                lookalike_payload = json.loads(response.read())
                lookalike_cookie = response.headers["Set-Cookie"].split(";", 1)[0]

            self.assertFalse(lookalike_payload["isAdmin"])
            self.assertEqual(lookalike_payload["role"], "user")
            self.assertEqual(lookalike_payload["redirectTo"], "user_menu.html")

            with self.assertRaises(HTTPError) as forbidden_ctx:
                urlopen(Request(base_url + "/api/admin/overview", headers={"Cookie": lookalike_cookie}))
            self.assertEqual(forbidden_ctx.exception.code, 403)
            forbidden_ctx.exception.close()
        finally:
            http_server.shutdown()
            http_server.server_close()
            worker.join()


if __name__ == "__main__":
    unittest.main()
