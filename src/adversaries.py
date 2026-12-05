from dataclasses import dataclass
from models import Side


@dataclass(frozen=True)
class AdversarialTrader:
    name: str
    intensity: float

    def fill_multiplier(self, distance: float, step: int) -> float:
        return self.intensity / (1.0 + distance)


class InformedTrader(AdversarialTrader):
    def __init__(self) -> None:
        super().__init__("informed", 0.32)


class MomentumTrader(AdversarialTrader):
    def __init__(self) -> None:
        super().__init__("momentum", 0.18)

    def fill_multiplier(self, distance: float, step: int) -> float:
        return super().fill_multiplier(distance, step) * (1.5 if step % 20 < 8 else 0.7)


class NoiseTrader(AdversarialTrader):
    def __init__(self) -> None:
        super().__init__("noise", 0.12)


class LiquidityManipulator(AdversarialTrader):
    def __init__(self) -> None:
        super().__init__("liquidity_manipulator", 0.08)

    def should_cancel(self, step: int) -> bool:
        return step % 9 == 0


class CompetitorMarketMaker(AdversarialTrader):
    def __init__(self) -> None:
        super().__init__("competitor_market_maker", 0.16)

    def quote(self, reference: float, step: int) -> tuple[Side, float, int]:
        side = Side.BUY if step % 2 else Side.SELL
        price = reference - 0.10 if side is Side.BUY else reference + 0.10
        return side, round(price, 2), 5

