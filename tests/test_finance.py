from decimal import Decimal

import pytest

from finance import LoanTerms, calculate, find_principal, parse_loan


@pytest.mark.parametrize("text, principal, rate, months", [
    ("Vay 500 triệu lãi 9%/năm trong 20 năm", 500_000_000, "9", 240),
    ("vay 500.000.000đ, 8,5 % một năm, 5 năm", 500_000_000, "8.5", 60),
    ("vay 1 tỷ 500 triệu 0,8%/tháng 36 tháng", 1_500_000_000, "9.6", 36),
    ("vay 2 tỷ rưỡi 10.5% 1 năm 6 tháng", 2_500_000_000, "10.5", 18),
    ("Lương 20 triệu, vay 300tr lãi 12%/năm 2 năm rưỡi", 300_000_000, "12", 30),
])
def test_parse(text, principal, rate, months):
    t, missing = parse_loan(text)
    assert not missing
    assert (t.principal, t.annual_rate, t.months) == (principal, Decimal(rate), months)


@pytest.mark.parametrize("text, missing", [
    ("vay 500 triệu", ["lãi suất", "thời hạn vay"]),
    ("vay 70% của 3 tỷ lãi 9%/năm 20 năm", ["lãi suất"]),               # hai tỷ lệ %
    ("vay 1 tỷ 8% 1 năm trong 5 năm", ["thời hạn vay"]),                # hai thời hạn
    ("Lương 20 triệu mua xe 300 triệu 9%/năm 1 năm", ["số tiền vay"]),  # hai số tiền
])
def test_ambiguous_input_is_not_guessed(text, missing):
    assert parse_loan(text) == (None, missing)


def test_out_of_range_is_rejected():
    assert parse_loan("vay 100 triệu 9%/năm 1000 năm")[0] is None


def test_no_money():
    assert find_principal("Muốn vay cần điều kiện gì, từ đủ 18 tuổi?") is None


def test_against_month_by_month_schedule():
    """Đối chiếu công thức với cách cộng dồn từng tháng."""
    p, n, r = Decimal(500_000_000), 240, Decimal("9") / 1200
    res = calculate(LoanTerms(principal=500_000_000, annual_rate=Decimal(9), months=n))

    balance, interest = p, Decimal(0)
    for _ in range(n):
        interest += balance * r
        balance -= p / n
    assert abs(interest - res.equal_principal.total_interest) < 1

    balance = p
    for _ in range(n):
        balance = balance * (1 + r) - res.annuity.first_payment
    assert abs(balance) < 500       # chỉ còn sai số làm tròn đồng


def test_zero_rate():
    res = calculate(LoanTerms(principal=12_000_000, annual_rate=Decimal(0), months=12))
    assert res.annuity.first_payment == 1_000_000 and res.annuity.total_interest == 0
