class PaymentFailed(Exception):
    pass


class Payments:
    """Charges cards through our payment provider."""

    def __init__(self, provider):
        self.provider = provider

    def charge(self, card, pence):
        try:
            self.provider.post("/charges", {"card": card, "amount": pence})
        except TimeoutError as error:
            raise PaymentFailed("Payment didn't go through. Please try again.") from error
