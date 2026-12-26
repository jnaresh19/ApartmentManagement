from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


@dataclass(frozen=True)
class PaymentState:
    amount_received: int
    due: int
    status: str
    remarks: str | None


def rounded_equal_share(total_amount: int, flat_count: int) -> int:
    """Return an independently rounded whole-rupee share for each flat."""
    if total_amount < 0:
        raise ValueError("Total amount cannot be negative")
    if flat_count <= 0:
        raise ValueError("Flat count must be greater than zero")
    return int((Decimal(total_amount) / Decimal(flat_count)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def calculate_payment_state(
    maintenance_charge: int, amount_received: int, remarks: str | None = None
) -> PaymentState:
    """Validate a monthly aggregate payment and derive its due/status."""
    if maintenance_charge <= 0:
        raise ValueError("Maintenance charge must be greater than zero")
    if amount_received < 0:
        raise ValueError("Amount received cannot be negative")
    if amount_received > maintenance_charge:
        raise ValueError("Amount received cannot exceed the maintenance charge")

    due = maintenance_charge - amount_received
    if due == 0:
        return PaymentState(amount_received, due, "DONE", None)
    if amount_received == 0:
        return PaymentState(amount_received, due, "PENDING", None)

    reason = (remarks or "").strip()
    if not reason:
        raise ValueError("Remarks are required for a partial payment")
    return PaymentState(amount_received, due, "PARTIAL", reason)
