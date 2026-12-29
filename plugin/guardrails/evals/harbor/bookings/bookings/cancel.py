def cancel_sailing(store, credits, sailing_id):
    """We cancelled it, so each customer gets travel credit for what they paid."""
    for booking in store.bookings.values():
        if booking["sailing"] == sailing_id and booking["passengers"]:
            credits.give(booking["id"], months_valid=12)
