def describe(vehicle):
    if not vehicle:
        return None
    return {"plate": vehicle["plate"], "length_cm": vehicle["length_cm"]}
