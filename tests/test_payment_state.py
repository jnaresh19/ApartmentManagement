import pytest

from data_model.domain import calculate_payment_state, rounded_equal_share


def test_unpaid_charge_is_pending():
    state = calculate_payment_state(960, 0)
    assert (state.due, state.status, state.remarks) == (960, "PENDING", None)


def test_partial_payment_requires_and_keeps_reason():
    with pytest.raises(ValueError, match="Remarks are required"):
        calculate_payment_state(960, 860)
    state = calculate_payment_state(960, 860, "  Owner issues  ")
    assert (state.due, state.status, state.remarks) == (100, "PARTIAL", "Owner issues")


def test_full_payment_is_done():
    state = calculate_payment_state(960, 960)
    assert (state.due, state.status, state.remarks) == (0, "DONE", None)


def test_equal_share_rounds_each_flat_independently_half_up():
    assert rounded_equal_share(91, 2) == 46
    assert rounded_equal_share(100, 3) == 33


@pytest.mark.parametrize("charge,received", [(960, -1), (960, 961), (0, 0)])
def test_invalid_payment_values_are_rejected(charge, received):
    with pytest.raises(ValueError):
        calculate_payment_state(charge, received)
