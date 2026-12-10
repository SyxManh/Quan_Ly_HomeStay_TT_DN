from dataclasses import dataclass

@dataclass(frozen=True)
class BookingAmounts:
    subtotal: float
    discount: float
    total: float
    deposit_percent: float
    deposit: float
    remaining: float

    @classmethod
    def calculate(cls, subtotal, discount=0, deposit_percent=30.0):
        total=max(0.0,float(subtotal)-float(discount))
        deposit=round(total*float(deposit_percent)/100)
        return cls(float(subtotal),float(discount),total,float(deposit_percent),deposit,total-deposit)
