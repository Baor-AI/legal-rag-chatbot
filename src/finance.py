"""
Đọc thông số khoản vay từ câu hỏi tiếng Việt và tính lịch trả nợ
===============================================================
Mọi con số đều do code đọc và tính, không giao cho LLM: LLM tính sai lãi mà
vẫn trả lời trôi chảy, khách hàng khó phát hiện.
"""

import re
from decimal import ROUND_HALF_UP, Decimal

from pydantic import BaseModel, Field

UNITS = {
    "tỷ": 10**9, "tỉ": 10**9, "triệu": 10**6, "tr": 10**6,
    "nghìn": 10**3, "ngàn": 10**3, "k": 10**3,
    "đồng": 1, "đ": 1, "vnđ": 1, "vnd": 1,
}
_N = r"\d+(?:[.,]\d+)*"
_UNIT = "|".join(sorted(UNITS, key=len, reverse=True))
MONEY_RE = re.compile(
    rf"(?<![\w.,])(?:{_N}\s*(?:{_UNIT})\b(?:\s*rưỡi\b)?[\s,]*(?:và\s+)?)+", re.IGNORECASE)
MONEY_PART_RE = re.compile(rf"({_N})\s*({_UNIT})\b(\s*rưỡi\b)?", re.IGNORECASE)
RATE_RE = re.compile(
    rf"({_N})\s*(?:%|phần trăm)(?:\s*(?:/|một|mỗi|trên)?\s*(năm|tháng)\b)?", re.IGNORECASE)
TERM_RE = re.compile(
    rf"(?<![\w.,])({_N})\s*(năm|tháng)\b(\s*rưỡi\b)?(?:\s*(?:và\s+)?(\d+)\s*tháng\b)?", re.IGNORECASE)


class LoanTerms(BaseModel):
    principal:   int     = Field(ge=100_000, le=10**13)      # đồng
    annual_rate: Decimal = Field(ge=0, le=100)               # %/năm
    months:      int     = Field(ge=1, le=600)
    rate_unit_assumed: bool = False      # câu hỏi không nói %/năm hay %/tháng


class Repayment(BaseModel):
    first_payment: int
    last_payment:  int
    total_interest: int


class LoanResult(BaseModel):
    terms: LoanTerms
    annuity: Repayment            # gốc + lãi chia đều
    equal_principal: Repayment    # gốc chia đều, lãi theo dư nợ giảm dần


def to_decimal(text: str) -> Decimal:
    """ "500.000.000" → 500000000; "1,5" và "1.5" → 1.5; "1.234,5" → 1234.5 """
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", text):
        return Decimal(re.sub(r"[.,]", "", text))
    whole, sep, frac = text.replace(",", ".").rpartition(".")
    return Decimal(f"{whole.replace('.', '')}.{frac}" if sep else text)


def _amount(match: re.Match) -> int:
    total = Decimal(0)
    for num, unit, half in MONEY_PART_RE.findall(match[0]):
        total += (to_decimal(num) + (Decimal("0.5") if half else 0)) * UNITS[unit.lower()]
    return int(total)


def find_principal(text: str) -> int | None:
    """Có nhiều số tiền thì chỉ nhận số đứng ngay sau "vay"; không chắc thì trả None."""
    found = [(m.start(), _amount(m)) for m in MONEY_RE.finditer(text)]
    if len({v for _, v in found}) <= 1:
        return found[0][1] if found else None
    after_loan = {v for pos, v in found
                  if re.search(r"\bvay\s+(?:\w+\s+){0,2}$", text[:pos], re.IGNORECASE)}
    return after_loan.pop() if len(after_loan) == 1 else None


def parse_loan(text: str) -> tuple[LoanTerms | None, list[str]]:
    """Trả về (thông số, các mục còn thiếu hoặc không rõ)."""
    principal = find_principal(text)
    rates = {(to_decimal(n), (u or "").lower()) for n, u in RATE_RE.findall(text)}
    terms = set()
    for num, unit, half, extra in TERM_RE.findall(RATE_RE.sub(" ", text)):
        value = to_decimal(num) + (Decimal("0.5") if half else 0)
        terms.add(value * (12 if unit.lower() == "năm" else 1) + int(extra or 0))

    missing = []
    if principal is None:
        missing.append("số tiền vay")
    if len(rates) != 1:
        missing.append("lãi suất")
    if len(terms) != 1 or (term := terms.copy().pop()) != int(term):
        missing.append("thời hạn vay")
    if missing:
        return None, missing

    rate, unit = rates.pop()
    try:
        return LoanTerms(principal=principal, annual_rate=rate * 12 if unit == "tháng" else rate,
                         months=int(terms.pop()), rate_unit_assumed=not unit), []
    except ValueError:
        return None, ["thông số hợp lệ (tối đa 600 tháng, lãi suất tối đa 100%/năm)"]


def _dong(x: Decimal) -> int:
    return int(x.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def calculate(t: LoanTerms) -> LoanResult:
    p, n, r = Decimal(t.principal), t.months, t.annual_rate / 1200
    pay = p / n if r == 0 else p * r / (1 - (1 + r) ** -n)
    part = p / n
    return LoanResult(
        terms=t,
        annuity=Repayment(first_payment=_dong(pay), last_payment=_dong(pay),
                          total_interest=_dong(pay * n - p)),
        equal_principal=Repayment(first_payment=_dong(part + p * r),
                                  last_payment=_dong(part + part * r),
                                  total_interest=_dong(p * r * (n + 1) / 2)))


def vnd(x: int) -> str:
    return f"{x:,}".replace(",", ".") + " đồng"


def describe(res: LoanResult) -> str:
    t, a, e = res.terms, res.annuity, res.equal_principal
    rate = f"{t.annual_rate:f}".rstrip("0").rstrip(".") if "." in f"{t.annual_rate:f}" \
        else f"{t.annual_rate:f}"
    note = " (câu hỏi không ghi đơn vị nên hiểu là %/năm)" if t.rate_unit_assumed else ""
    return (
        f"Khoản vay {vnd(t.principal)}, lãi suất {rate.replace('.', ',')}%/năm{note}, {t.months} tháng:\n"
        f"- Gốc và lãi chia đều: mỗi tháng {vnd(a.first_payment)}, tổng lãi {vnd(a.total_interest)}.\n"
        f"- Gốc chia đều, lãi theo dư nợ giảm dần: tháng đầu {vnd(e.first_payment)}, "
        f"tháng cuối {vnd(e.last_payment)}, tổng lãi {vnd(e.total_interest)}.\n"
        "Ước tính với lãi suất cố định suốt kỳ vay, chưa gồm phí và lãi suất thả nổi.")
