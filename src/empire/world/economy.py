"""Immutable fiscal state: taxation, debt, currency debasement, and inflation."""

from dataclasses import dataclass, replace


@dataclass(frozen=True, slots=True)
class FiscalState:
    gold: float
    tax_rate: float = 0.15
    debt: float = 0.0
    interest_per_day: float = 0.005
    coin_purity: float = 1.0
    inflation: float = 1.0

    def __post_init__(self) -> None:
        if not (0.0 <= self.tax_rate <= 0.60):
            raise ValueError("tax_rate phải nằm trong khoảng 0.0 -> 0.60.")
        if self.inflation < 0.5:
            raise ValueError("inflation không hợp lệ.")

    def effective_cost(self, base_cost: float) -> int:
        return max(1, round(base_cost * self.inflation))


def tick_fiscal(
    fiscal: FiscalState,
    *,
    taxable_population: int,
    trade_income: float,
    military_upkeep_gold: float,
    debase_coin: bool = False,
) -> tuple[FiscalState, float, str | None]:
    tax_income = taxable_population * fiscal.tax_rate * 2.0
    interest_cost = fiscal.debt * fiscal.interest_per_day
    net = tax_income + trade_income - military_upkeep_gold - interest_cost

    gold = fiscal.gold + net
    debt = fiscal.debt
    purity = fiscal.coin_purity
    inflation = fiscal.inflation
    note: str | None = None

    if debase_coin and purity > 0.35:
        gold += 80.0
        purity = round(max(0.30, purity - 0.10), 2)
        inflation = round(min(3.5, inflation + 0.18), 2)
        note = "Pha loãng tiền tệ: thêm vàng khẩn cấp nhưng lạm phát tăng vọt!"

    if gold < 0:
        debt += abs(gold)
        gold = 0.0
        note = note or "Ngân khố cạn — đế chế phải vay nợ để duy trì bộ máy."

    unrest_delta = (
        max(0.0, (fiscal.tax_rate - 0.20) * 12.0)
        + max(0.0, (inflation - 1.2) * 3.0)
    )

    updated = replace(
        fiscal,
        gold=round(gold, 2),
        debt=round(debt, 2),
        coin_purity=purity,
        inflation=inflation,
    )
    return updated, round(unrest_delta, 2), note
