from math import ceil, floor

from models import MarketState, Quote
from fair_value import FairValueEngine


class AdaptiveMarketMaker:
    def __init__(self, tick_size: float = 0.01, base_half_spread: float = 0.25, risk_aversion: float = 0.02) -> None:
        self.tick_size = tick_size
        self.base_half_spread = base_half_spread
        self.risk_aversion = risk_aversion
        self.fair_value_engine = FairValueEngine()

    def quote(self, state: MarketState, inventory: int, max_inventory: int) -> Quote:
        if not state.best_bid or not state.best_ask or state.volatility > 0.02:
            return Quote(None, None, 0, 0, False, "wide_or_empty_market")
        fair_value = self.fair_value_engine.estimate(state)
        inventory_ratio = inventory / max(1, max_inventory)
        reservation = fair_value.value + 0.35 * state.ofi * max(state.best_ask - state.best_bid, self.tick_size)
        reservation -= inventory_ratio * (0.5 + 10.0 * state.volatility)
        half = self.base_half_spread + 8.0 * state.volatility + 0.35 * state.toxicity
        bid = floor((reservation - half) / self.tick_size) * self.tick_size
        ask = ceil((reservation + half) / self.tick_size) * self.tick_size
        if ask <= bid:
            ask = bid + self.tick_size
        qty = max(1, round(8 * (1.0 - 0.5 * state.toxicity)))
        bid_qty = max(0, round(qty * (1.0 - max(0.0, inventory_ratio))))
        ask_qty = max(0, round(qty * (1.0 + max(0.0, inventory_ratio))))
        return Quote(round(bid, 8), round(ask, 8), bid_qty, ask_qty)


class FixedSpreadMarketMaker(AdaptiveMarketMaker):
    """Naive benchmark: no inventory, volatility, or toxicity adaptation."""

    def quote(self, state: MarketState, inventory: int, max_inventory: int) -> Quote:
        half = self.base_half_spread
        bid = floor((state.mid - half) / self.tick_size) * self.tick_size
        ask = ceil((state.mid + half) / self.tick_size) * self.tick_size
        return Quote(round(bid, 8), round(ask, 8), 8, 8)


class InventoryAwareMarketMaker(AdaptiveMarketMaker):
    """Intermediate benchmark with inventory skew but no toxicity signal."""

    def quote(self, state: MarketState, inventory: int, max_inventory: int) -> Quote:
        neutral = MarketState(state.step, state.best_bid, state.best_ask, state.bid_depth, state.ask_depth, state.last_price, state.mid, state.microprice, 0.0, state.imbalance, state.ofi, 0.0)
        return super().quote(neutral, inventory, max_inventory)

