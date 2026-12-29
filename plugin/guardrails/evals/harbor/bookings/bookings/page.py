from .vehicles import describe


def vehicle_line(booking):
    vehicle = describe(booking["vehicle"])
    if not vehicle:
        return "No vehicle"
    return f"{vehicle['plate']}, {vehicle['length_cm']} cm"
