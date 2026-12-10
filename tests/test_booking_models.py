import unittest
from server.modules.booking.models import BookingAmounts

class BookingAmountTests(unittest.TestCase):
    def test_default_deposit_is_thirty_percent(self):
        amount=BookingAmounts.calculate(1_000_000,0)
        self.assertEqual(amount.deposit,300_000)
        self.assertEqual(amount.remaining,700_000)

    def test_discount_applied_before_deposit(self):
        amount=BookingAmounts.calculate(1_000_000,100_000)
        self.assertEqual(amount.total,900_000)
        self.assertEqual(amount.deposit,270_000)

if __name__=="__main__":
    unittest.main()
