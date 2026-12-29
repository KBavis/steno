from .payments import PaymentFailed

SEAT = 1200
VEHICLE = 4500


def price(passengers, vehicle):
    return SEAT * len(passengers) + (VEHICLE if vehicle else 0)


def book(store, payments, sailing_id, passengers, card, vehicle=None):
    booking = store.reserve(sailing_id, passengers, vehicle)
    try:
        payments.charge(card, price(passengers, vehicle))
    except PaymentFailed:
        store.release(booking["id"])
        raise
    return booking
