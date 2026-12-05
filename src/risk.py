from dataclasses import dataclass

from models import Quote, RiskDecision


@dataclass
class RiskLimits:
    max_inventory: int = 100
    max_order_size: int = 20
    max_open_orders: int = 2
    max_loss: float = 500.0
    stale_after_steps: int = 3
    max_drawdown: float = 0.10


class RiskManager:
    def __init__(self, limits: RiskLimits | None = None) -> None:
        self.limits = limits or RiskLimits()
        self.killed = False

    def kill(self) -> None:
        self.killed = True

    def authorize(self, quote: Quote, inventory: int, pnl: float, step_age: int = 0, drawdown: float = 0.0, open_orders: int = 0) -> RiskDecision:
        if self.killed:
            return RiskDecision(False, 0, 0, "kill_switch")
        if step_age > self.limits.stale_after_steps:
            return RiskDecision(False, 0, 0, "stale_market")
        if pnl <= -self.limits.max_loss:
            self.killed = True
            return RiskDecision(False, 0, 0, "loss_limit")
        if drawdown >= self.limits.max_drawdown:
            self.killed = True
            return RiskDecision(False, 0, 0, "drawdown_limit")
        if open_orders > self.limits.max_open_orders:
            return RiskDecision(False, 0, 0, "open_order_limit")
        if not quote.valid:
            return RiskDecision(False, 0, 0, quote.reason or "invalid_quote")
        bid_capacity = max(0, self.limits.max_inventory - inventory)
        ask_capacity = max(0, self.limits.max_inventory + inventory)
        bid_qty = min(self.limits.max_order_size, max(0, quote.bid_qty), bid_capacity)
        ask_qty = min(self.limits.max_order_size, max(0, quote.ask_qty), ask_capacity)
        if bid_qty == 0 and ask_qty == 0:
            return RiskDecision(False, 0, 0, "inventory_limit")
        return RiskDecision(True, bid_qty, ask_qty)

