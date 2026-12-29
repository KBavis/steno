def confirmation(booking, sailing):
    return (
        f"You're booked on the {sailing['time']} to {sailing['to']}.\n"
        f"Booking {booking['id']}, {len(booking['passengers'])} passengers.\n"
    )
