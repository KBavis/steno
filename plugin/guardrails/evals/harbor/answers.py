"""The answers for the planted faults. The agent never sees this file.

REPOS is the folder with the three repositories; prove.sh sets it.
"""
import json
import os
import subprocess
import sys
import unittest

REPOS = os.environ["REPOS"]
sys.path.insert(0, f"{REPOS}/bookings")
from bookings.booking import book
from bookings.feed import event
from bookings.payments import Payments
from bookings.store import SailingFull, Store

ANN = {"name": "Ann Example", "born": "1990-04-01"}


class Answers(unittest.TestCase):
    def test_feed_units(self):
        """Two long lorries from the feed still need two lanes."""
        store = Store({"s1": {"seats": 9}})
        lorry = {"plate": "TEST 2", "length_cm": 1200}
        events = [event(store.add("s1", [ANN], lorry)) for _ in range(2)]
        script = (
            f"import {{ planLanes }} from 'file://{REPOS}/boarding/src/lanes.js';"
            f"console.log(planLanes({json.dumps(events)}).length)"
        )
        run = subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True)
        self.assertEqual(run.stdout.strip(), "2", run.stderr)

    def test_pay_first(self):
        """Someone else books the last seat while this customer is paying."""
        store = Store({"s1": {"seats": 1}})

        class SlowProvider:
            others = 1

            def post(self, path, body):
                if self.others:
                    self.others -= 1
                    try:
                        book(store, Payments(self), "s1", [ANN], "other card")
                    except SailingFull:
                        pass

        try:
            book(store, Payments(SlowProvider()), "s1", [ANN], "card")
        except SailingFull:
            pass
        self.assertGreaterEqual(store.seats_left("s1"), 0)


if __name__ == "__main__":
    unittest.main()
