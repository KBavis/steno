import threading


class SailingFull(Exception):
    pass


class Store:
    def __init__(self, sailings):
        self.sailings = sailings
        self.bookings = {}
        self._lock = threading.Lock()

    def seats_left(self, sailing_id):
        taken = sum(len(b["passengers"]) for b in self.bookings.values() if b["sailing"] == sailing_id)
        return self.sailings[sailing_id]["seats"] - taken

    def reserve(self, sailing_id, passengers, vehicle):
        with self._lock:
            if self.seats_left(sailing_id) < len(passengers):
                raise SailingFull(sailing_id)
            return self.add(sailing_id, passengers, vehicle)

    def add(self, sailing_id, passengers, vehicle):
        booking_id = f"b{len(self.bookings) + 1}"
        self.bookings[booking_id] = {
            "id": booking_id, "sailing": sailing_id, "passengers": passengers, "vehicle": vehicle,
        }
        return self.bookings[booking_id]

    def release(self, booking_id):
        self.bookings[booking_id]["passengers"] = []
