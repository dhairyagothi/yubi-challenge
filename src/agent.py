from dataclasses import dataclass

from config import MarketMindConfig
from models import MarketState, Quote, RiskDecision
from risk import RiskLimits, RiskManager
from strategy import AdaptiveMarketMaker


@dataclass
class AgentDecision:
    quote: Quote
    risk: RiskDecision


class MarketMindAgent:
    """Exchange-neutral decision facade for live adapters and replay tests."""

    def __init__(self, config: MarketMindConfig | None = None) -> None:
        self.config = config or MarketMindConfig()
        self.strategy = AdaptiveMarketMaker(self.config.tick_size, self.config.base_half_spread)
        self.risk = RiskManager(RiskLimits(max_inventory=self.config.max_inventory, max_order_size=self.config.max_order_size))

    def decide(self, state: MarketState, inventory: int, pnl: float, drawdown: float = 0.0, open_orders: int = 0) -> AgentDecision:
        quote = self.strategy.quote(state, inventory, self.config.max_inventory)
        risk = self.risk.authorize(quote, inventory, pnl, drawdown=drawdown, open_orders=open_orders)
        if risk.allowed:
            quote = Quote(quote.bid, quote.ask, risk.bid_qty, risk.ask_qty)
        return AgentDecision(quote, risk)

