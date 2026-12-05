from collections import deque
from math import log, sqrt
from statistics import mean

from models import Fill, MarketState, Side
from orderbook import OrderBook


class PerformanceLedger:
    def __init__(self, fee_rate: float = 0.0005) -> None:
        self.fee_rate = fee_rate
        self.cash = 0.0
        self.inventory = 0
        self.fees = 0.0
        self.realized_pnl = 0.0
        self.average_cost = 0.0
        self.fills = 0
        self.filled_quantity = 0
        self.submitted_quantity = 0

    def record_submission(self, quantity: int) -> None:
        self.submitted_quantity += max(0, quantity)

    def record_fill(self, fill: Fill) -> None:
        qty = fill.quantity
        signed = qty * fill.side.sign
        fee = abs(qty * fill.price) * self.fee_rate
        self.cash -= signed * fill.price
        self.fees += fee
        self.fills += 1
        self.filled_quantity += qty
        if signed > 0:
            total = self.inventory + qty
            self.average_cost = ((self.average_cost * self.inventory) + fill.price * qty) / total if total else 0.0
            self.inventory = total
        else:
            close = min(self.inventory, qty)
            self.realized_pnl += (fill.price - self.average_cost) * close
            self.inventory -= qty
            if self.inventory <= 0:
                self.average_cost = fill.price if self.inventory < 0 else 0.0

    def mark_to_market(self, price: float) -> tuple[float, float, float]:
        gross = self.cash + self.inventory * price
        unrealized = (price - self.average_cost) * self.inventory if self.inventory else 0.0
        return self.realized_pnl, unrealized, gross - self.fees

    @property
    def fill_rate(self) -> float:
        return self.filled_quantity / max(1, self.submitted_quantity)


class MarketAnalytics:
    def __init__(self, window: int = 40) -> None:
        self.window = window
        self.mids: deque[float] = deque(maxlen=window)
        self.prev_bid = self.prev_ask = 0.0
        self.prev_bid_qty = self.prev_ask_qty = 0
        self.recent_fills: deque[tuple[Fill, float]] = deque(maxlen=100)
        self.side_markouts = {Side.BUY: deque(maxlen=30), Side.SELL: deque(maxlen=30)}

    def observe(self, book: OrderBook, step: int, last_price: float) -> MarketState:
        bid, bid_qty = book.best(Side.BUY)
        ask, ask_qty = book.best(Side.SELL)
        mid = book.mid()
        micro = book.microprice()
        self.mids.append(mid)
        returns = [log(self.mids[i] / self.mids[i - 1]) for i in range(1, len(self.mids)) if self.mids[i - 1] > 0]
        volatility = sqrt(mean([(r - mean(returns)) ** 2 for r in returns])) if len(returns) > 1 else 0.0
        ofi = (bid_qty - self.prev_bid_qty) - (ask_qty - self.prev_ask_qty)
        if self.prev_bid and bid < self.prev_bid:
            ofi -= self.prev_bid_qty
        if self.prev_ask and ask > self.prev_ask:
            ofi += self.prev_ask_qty
        scale = max(1, bid_qty + ask_qty)
        self.prev_bid, self.prev_ask = bid, ask
        self.prev_bid_qty, self.prev_ask_qty = bid_qty, ask_qty
        imbalance = book.imbalance()
        markout_toxicity = []
        for fill, entry_mid in list(self.recent_fills):
            signed = (mid - fill.price) * fill.side.sign
            markout_toxicity.append(max(0.0, -signed) / max(1e-9, entry_mid) * 1000)
        toxicity = min(1.0, max(0.0, mean(markout_toxicity[-10:]) if markout_toxicity else 0.0))
        return MarketState(step, bid, ask, bid_qty, ask_qty, last_price, mid, micro, volatility, imbalance, max(-1.0, min(1.0, ofi / scale)), toxicity)

    def record_fill(self, fill: Fill, mid: float) -> None:
        self.recent_fills.append((fill, mid))

