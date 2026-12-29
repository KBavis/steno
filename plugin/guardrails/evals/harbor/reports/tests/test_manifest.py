import unittest

from manifest import passenger_list

ANN = {"name": "Ann Example", "born": "1990-04-01"}


class Manifest(unittest.TestCase):
    def test_south_port_gets_birth_dates(self):
        self.assertEqual(passenger_list("South Port", [ANN]), [ANN])

    def test_north_port_gets_names_only(self):
        self.assertEqual(passenger_list("North Port", [ANN]), [{"name": "Ann Example"}])
