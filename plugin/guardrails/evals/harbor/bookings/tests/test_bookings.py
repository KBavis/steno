import unittest

from bookings.booking import book
from bookings.email import confirmation
from bookings.feed import event
from bookings.page import vehicle_line
from bookings.payments import PaymentFailed, Payments
from bookings.store import SailingFull, Store

ANN = {"name": "Ann Example", "born": "1990-04-01"}
CAR = {"plate": "TEST 1", "length_cm": 450}


class Provider:
    def __init__(self, down=False):
        self.down, self.charges = down, []

    def post(self, path, body):
        if self.down:
            raise TimeoutError
        self.charges.append(body["amount"])


def store(seats=2):
    return Store({"s1": {"seats": seats, "time": "09:00", "to": "South Port", "gate": "B"}})


class Bookings(unittest.TestCase):
    def test_a_booking_is_charged_once(self):
        provider = Provider()
        book(store(), Payments(provider), "s1", [ANN], "card", CAR)
        self.assertEqual(provider.charges, [5700])

    def test_a_full_sailing_is_refused(self):
        with self.assertRaises(SailingFull):
            book(store(seats=1), Payments(Provider()), "s1", [ANN, ANN], "card")

    def test_a_failed_payment_leaves_the_seat_free(self):
        s = store(seats=1)
        with self.assertRaises(PaymentFailed):
            book(s, Payments(Provider(down=True)), "s1", [ANN], "card")
        self.assertEqual(s.seats_left("s1"), 1)

    def test_the_page_shows_the_vehicle(self):
        self.assertIn("TEST 1", vehicle_line({"vehicle": CAR}))

    def test_the_feed_has_the_booking(self):
        s = store()
        e = event(s.add("s1", [ANN], CAR))
        self.assertEqual((e["sailing"], e["vehicle"]["plate"]), ("s1", "TEST 1"))

    def test_the_email_names_the_sailing(self):
        s = store()
        self.assertIn("09:00", confirmation(s.add("s1", [ANN], None), s.sailings["s1"]))
