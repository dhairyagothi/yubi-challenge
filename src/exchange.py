import random
from dataclasses import dataclass
from typing import Callable, Dict, List

from adversaries import CompetitorMarketMaker, InformedTrader, LiquidityManipulator, MomentumTrader, NoiseTrader
from models import Fill, Order, OrderStatus, Quote, Side
from orderbook import PriceTimeOrderBook


class SimulatedExchange:
    """Deterministic local adapter; replace this class with the tournament API adapter."""

    def __init__(self, seed: int = 7, start_price: float = 100.0) -> None:
        self.rng = random.Random(seed)
        self.reference = start_price
        self.step_no = 0
        self.orders: Dict[str, Order] = {}
        self.book = PriceTimeOrderBook()
        self._next_id = 1
        self.last_trade = start_price
        self.fills: List[Fill] = []
        self.adversaries = [InformedTrader(), MomentumTrader(), NoiseTrader(), LiquidityManipulator(), CompetitorMarketMaker()]
        self.on_fill: Callable[[Fill], None] | None = None

    def market_snapshot(self) -> tuple[float, float, int, int, float]:
        spread = 0.12 + abs(self.rng.gauss(0, 0.03))
        bid = round(self.reference - spread, 2)
        ask = round(self.reference + spread, 2)
        depth = 20 + self.rng.randrange(40)
        return bid, ask, depth, depth + self.rng.randrange(-8, 9), self.last_trade

    def replace_quotes(self, quote: Quote) -> None:
        for order in self.orders.values():
            if order.status in (OrderStatus.OPEN, OrderStatus.PARTIALLY_FILLED):
                order.status = OrderStatus.CANCELLED
        self.orders = {k: v for k, v in self.orders.items() if v.status not in (OrderStatus.CANCELLED, OrderStatus.FILLED)}
        if quote.bid is not None and quote.bid_qty:
            self._add(Side.BUY, quote.bid, quote.bid_qty)
        if quote.ask is not None and quote.ask_qty:
            self._add(Side.SELL, quote.ask, quote.ask_qty)

    def _add(self, side: Side, price: float, quantity: int) -> None:
        oid = f"mm-{self._next_id}"
        self._next_id += 1
        order = Order(oid, side, price, quantity, quantity, client_id=oid)
        self.orders[oid] = self.book.submit(order)

    def cancel(self, order_id: str) -> bool:
        order = self.orders.get(order_id)
        return self.book.cancel(order_id) if order else False

    def reconcile(self) -> bool:
        return self.book.reconcile(self.orders.values())

    def step(self) -> list[Fill]:
        self.step_no += 1
        drift = self.rng.gauss(0.0, 0.22)
        if self.step_no % 80 == 0:
            drift += self.rng.choice((-1, 1)) * self.rng.uniform(0.4, 1.0)
        self.reference = max(1.0, self.reference + drift)
        fills: list[Fill] = []
        # Adversaries use the same book: some take liquidity, while the
        # competitor posts a resting quote that participates in queue order.
        adversary = self.adversaries[self.step_no % len(self.adversaries)]
        if isinstance(adversary, CompetitorMarketMaker):
            side, price, qty = adversary.quote(self.reference, self.step_no)
            oid = f"adv-{self.step_no}"
            self.book.submit(Order(oid, side, price, qty, qty, client_id=oid))
        else:
            side = Side.BUY if (self.reference - self.last_trade) >= 0 else Side.SELL
            if isinstance(adversary, NoiseTrader) and self.rng.random() < 0.5:
                side = Side.BUY if side is Side.SELL else Side.SELL
            price = self.reference + 0.6 if side is Side.BUY else self.reference - 0.6
            fills.extend(self.book.aggressive(side, price, 3 + self.rng.randrange(4), self.step_no))
            for fill in fills:
                if not fill.order_id.startswith("mm-"):
                    continue
                self.fills.append(fill)
                self.last_trade = fill.price
                if self.on_fill:
                    self.on_fill(fill)
        for order in list(self.orders.values()):
            distance = abs(order.price - self.reference)
            base_prob = 0.18 if distance < 0.45 else 0.06 if distance < 0.9 else 0.01
            base_prob += sum(a.fill_multiplier(distance, self.step_no) for a in self.adversaries) / len(self.adversaries)
            base_prob = min(0.9, base_prob)
            if self.rng.random() < base_prob and order.status in (OrderStatus.OPEN, OrderStatus.PARTIALLY_FILLED):
                taker_side = Side.SELL if order.side is Side.BUY else Side.BUY
                qty = min(order.remaining, max(1, self.rng.randrange(1, min(order.remaining, 6) + 1)))
                traded = self.book.aggressive(taker_side, order.price, qty, self.step_no)
                for fill in traded:
                    if not fill.order_id.startswith("mm-"):
                        continue
                    fills.append(fill)
                    self.fills.append(fill)
                    self.last_trade = fill.price
                    if self.on_fill:
                        self.on_fill(fill)
                order.status = OrderStatus.CANCELLED
        self.orders = {k: v for k, v in self.orders.items() if v.status not in (OrderStatus.CANCELLED, OrderStatus.FILLED)}
        return fills

