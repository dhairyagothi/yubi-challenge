from dataclasses import dataclass, field
from collections import defaultdict, deque
from typing import Deque, Dict, Iterable, Tuple

from models import Fill, Order, OrderStatus, Side


@dataclass
class OrderBook:
    bids: Dict[float, int] = field(default_factory=dict)
    asks: Dict[float, int] = field(default_factory=dict)

    def set_level(self, side: Side, price: float, quantity: int) -> None:
        levels = self.bids if side is Side.BUY else self.asks
        if quantity <= 0:
            levels.pop(price, None)
        else:
            levels[round(price, 8)] = quantity

    def best(self, side: Side) -> Tuple[float, int]:
        levels = self.bids if side is Side.BUY else self.asks
        if not levels:
            return (0.0, 0)
        price = max(levels) if side is Side.BUY else min(levels)
        return price, levels[price]

    def top(self, depth: int = 5) -> Iterable[Tuple[Side, float, int]]:
        for price in sorted(self.bids, reverse=True)[:depth]:
            yield Side.BUY, price, self.bids[price]
        for price in sorted(self.asks)[:depth]:
            yield Side.SELL, price, self.asks[price]

    def mid(self) -> float:
        bid, _ = self.best(Side.BUY)
        ask, _ = self.best(Side.SELL)
        return (bid + ask) / 2 if bid and ask else (bid or ask)

    def microprice(self) -> float:
        bid, bid_qty = self.best(Side.BUY)
        ask, ask_qty = self.best(Side.SELL)
        if not bid or not ask or bid_qty + ask_qty == 0:
            return self.mid()
        return (ask * bid_qty + bid * ask_qty) / (bid_qty + ask_qty)

    def imbalance(self) -> float:
        _, bid_qty = self.best(Side.BUY)
        _, ask_qty = self.best(Side.SELL)
        total = bid_qty + ask_qty
        return (bid_qty - ask_qty) / total if total else 0.0


class PriceTimeOrderBook:
    """Minimal price-time-priority book used by the exchange adapter.

    Orders at the same price are stored in submission order. Matching always
    consumes the best price first, then the oldest order at that price.
    """

    def __init__(self) -> None:
        self.orders: Dict[str, Order] = {}
        self.levels: Dict[Side, Dict[float, Deque[str]]] = {
            Side.BUY: defaultdict(deque), Side.SELL: defaultdict(deque)
        }
        self._sequence = 0

    def submit(self, order: Order) -> Order:
        if order.order_id in self.orders or any(o.client_id == order.client_id and order.client_id for o in self.orders.values()):
            order.status = OrderStatus.REJECTED
            return order
        self._sequence += 1
        order.created_seq = self._sequence
        order.status = OrderStatus.NEW
        self.orders[order.order_id] = order
        self._rest(order)
        order.status = OrderStatus.OPEN
        return order

    def _rest(self, order: Order) -> None:
        self.levels[order.side][order.price].append(order.order_id)

    def cancel(self, order_id: str) -> bool:
        order = self.orders.get(order_id)
        if not order or order.status not in (OrderStatus.OPEN, OrderStatus.PARTIALLY_FILLED):
            return False
        order.status = OrderStatus.CANCELLED
        return True

    def active(self) -> list[Order]:
        inactive = [oid for oid, order in self.orders.items() if order.status in (OrderStatus.CANCELLED, OrderStatus.FILLED, OrderStatus.REJECTED)]
        for oid in inactive:
            self.orders.pop(oid, None)
        return [o for o in self.orders.values() if o.status in (OrderStatus.OPEN, OrderStatus.PARTIALLY_FILLED)]

    def best(self, side: Side) -> tuple[float, int]:
        active = [o for o in self.active() if o.side is side]
        if not active:
            return 0.0, 0
        price = max(o.price for o in active) if side is Side.BUY else min(o.price for o in active)
        return price, sum(o.remaining for o in active if o.price == price)

    def aggressive(self, side: Side, price: float, quantity: int, step: int) -> list[Fill]:
        """Match a taker order against resting opposite-side liquidity."""
        fills: list[Fill] = []
        remaining = quantity
        while remaining > 0:
            candidates = [o for o in self.active() if o.side is not side and ((side is Side.BUY and o.price <= price) or (side is Side.SELL and o.price >= price))]
            if not candidates:
                break
            best_price = min(o.price for o in candidates) if side is Side.BUY else max(o.price for o in candidates)
            queue = sorted((o for o in candidates if o.price == best_price), key=lambda o: o.created_seq)
            maker = queue[0]
            traded = min(remaining, maker.remaining)
            maker.remaining -= traded
            maker.status = OrderStatus.FILLED if maker.remaining == 0 else OrderStatus.PARTIALLY_FILLED
            fills.append(Fill(maker.order_id, maker.side, maker.price, traded, step))
            remaining -= traded
        return fills

    def reconcile(self, exchange_orders: Iterable[Order]) -> bool:
        remote = {o.order_id: (o.status, o.remaining) for o in exchange_orders}
        local = {o.order_id: (o.status, o.remaining) for o in self.orders.values() if o.status not in (OrderStatus.CANCELLED, OrderStatus.FILLED)}
        return local == remote

