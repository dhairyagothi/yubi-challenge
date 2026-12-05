from dataclasses import dataclass
from math import sqrt

from analytics import MarketAnalytics, PerformanceLedger
from exchange import SimulatedExchange
from models import Fill, MarketState, Side
from orderbook import OrderBook
from risk import RiskLimits, RiskManager
from strategy import AdaptiveMarketMaker


@dataclass
class RunResult:
    steps: int
    executions: int
    quantity: int
    inventory: int
    cash: float
    pnl: float
    max_drawdown: float
    fill_rate: float
    toxicity: float
    realized_pnl: float = 0.0
    unrealized_pnl: float = 0.0
    fees: float = 0.0
    spread_capture: float = 0.0


class MarketMind:
    def __init__(self, seed: int = 7, limits: RiskLimits | None = None, strategy: AdaptiveMarketMaker | None = None) -> None:
        self.exchange = SimulatedExchange(seed=seed)
        self.analytics = MarketAnalytics()
        self.ledger = PerformanceLedger()
        self.strategy = strategy or AdaptiveMarketMaker()
        self.risk = RiskManager(limits)
        self.inventory = 0
        self.cash = 0.0
        self.fees = 0.0
        self.starting_equity = 10_000.0
        self.equity_peak = self.starting_equity
        self.max_drawdown = 0.0
        self.states: list[MarketState] = []
        self.exchange.on_fill = self._on_fill

    def _on_fill(self, fill: Fill) -> None:
        signed_qty = fill.quantity * fill.side.sign
        self.ledger.record_fill(fill)
        self.inventory = self.ledger.inventory
        self.cash = self.ledger.cash
        self.fees = self.ledger.fees
        self.analytics.record_fill(fill, self.states[-1].mid if self.states else fill.price)

    def run(self, steps: int = 1000) -> RunResult:
        for _ in range(steps):
            bid, ask, bid_qty, ask_qty, last = self.exchange.market_snapshot()
            book = OrderBook()
            book.set_level(Side.BUY, bid, bid_qty)
            book.set_level(Side.SELL, ask, ask_qty)
            state = self.analytics.observe(book, self.exchange.step_no, last)
            self.states.append(state)
            quote = self.strategy.quote(state, self.inventory, self.risk.limits.max_inventory)
            decision = self.risk.authorize(quote, self.inventory, self.mark_to_market(state.mid), drawdown=self.max_drawdown, open_orders=len(self.exchange.book.active()))
            if decision.allowed:
                quote = quote.__class__(quote.bid, quote.ask, decision.bid_qty, decision.ask_qty)
                self.ledger.record_submission(decision.bid_qty + decision.ask_qty)
                self.exchange.replace_quotes(quote)
            else:
                self.exchange.replace_quotes(quote.__class__(None, None, 0, 0, False, decision.reason))
            self.exchange.step()
            equity = self.starting_equity + self.mark_to_market(self.exchange.reference)
            self.equity_peak = max(self.equity_peak, equity)
            self.max_drawdown = max(self.max_drawdown, (self.equity_peak - equity) / self.equity_peak)
        final_mid = self.exchange.reference
        realized, unrealized, net = self.ledger.mark_to_market(final_mid)
        return RunResult(steps, len(self.exchange.fills), sum(f.quantity for f in self.exchange.fills), self.inventory, self.cash, net, self.max_drawdown, self.ledger.fill_rate, self.states[-1].toxicity if self.states else 0.0, realized, unrealized, self.fees, self._spread_capture())

    def mark_to_market(self, price: float) -> float:
        return self.cash + self.inventory * price - self.fees

    def _spread_capture(self) -> float:
        buys = [f.price for f in self.exchange.fills if f.side is Side.BUY]
        sells = [f.price for f in self.exchange.fills if f.side is Side.SELL]
        return (sum(sells) / len(sells) - sum(buys) / len(buys)) if buys and sells else 0.0

