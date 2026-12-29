from .vehicles import describe


def event(booking):
    return {
        "type": "booking.created",
        "id": booking["id"],
        "sailing": booking["sailing"],
        "passengers": booking["passengers"],
        "vehicle": describe(booking["vehicle"]),
    }
