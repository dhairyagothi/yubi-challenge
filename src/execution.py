from dataclasses import dataclass

from exchange import SimulatedExchange
from models import Order, OrderStatus, Quote, Side


@dataclass
class ExecutionReport:
    accepted: int = 0
    rejected: int = 0
    cancelled: int = 0


class ExecutionManager:
    """Idempotent execution facade; replace its adapter with Yubi's API client."""

    def __init__(self, exchange: SimulatedExchange) -> None:
        self.exchange = exchange
        self.client_orders: dict[str, Order] = {}

    def submit_quote(self, quote: Quote, client_prefix: str = "mm") -> ExecutionReport:
        report = ExecutionReport()
        if quote.bid is not None and quote.bid_qty:
            oid = f"{client_prefix}-bid"
            order = Order(oid, Side.BUY, quote.bid, quote.bid_qty, quote.bid_qty, client_id=oid)
            if oid in self.client_orders:
                report.rejected += 1
            else:
                self.client_orders[oid] = order
                self.exchange.orders[oid] = self.exchange.book.submit(order)
                report.accepted += 1
        if quote.ask is not None and quote.ask_qty:
            oid = f"{client_prefix}-ask"
            order = Order(oid, Side.SELL, quote.ask, quote.ask_qty, quote.ask_qty, client_id=oid)
            if oid in self.client_orders:
                report.rejected += 1
            else:
                self.client_orders[oid] = order
                self.exchange.orders[oid] = self.exchange.book.submit(order)
                report.accepted += 1
        return report

    def cancel(self, order_id: str) -> bool:
        return self.exchange.cancel(order_id)

    def reconcile(self) -> bool:
        return self.exchange.reconcile()

