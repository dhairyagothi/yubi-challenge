from dataclasses import dataclass
from enum import Enum
from typing import Optional


class Side(str, Enum):
    BUY = "buy"
    SELL = "sell"

    @property
    def sign(self) -> int:
        return 1 if self is Side.BUY else -1


class OrderStatus(str, Enum):
    NEW = "new"
    OPEN = "open"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass
class Order:
    order_id: str
    side: Side
    price: float
    quantity: int
    remaining: int
    status: OrderStatus = OrderStatus.OPEN
    client_id: str = ""
    created_seq: int = 0


@dataclass(frozen=True)
class Fill:
    order_id: str
    side: Side
    price: float
    quantity: int
    step: int


@dataclass(frozen=True)
class Quote:
    bid: Optional[float]
    ask: Optional[float]
    bid_qty: int
    ask_qty: int
    valid: bool = True
    reason: str = ""


@dataclass(frozen=True)
class MarketState:
    step: int
    best_bid: float
    best_ask: float
    bid_depth: int
    ask_depth: int
    last_price: float
    mid: float
    microprice: float
    volatility: float
    imbalance: float
    ofi: float
    toxicity: float


@dataclass(frozen=True)
class RiskDecision:
    allowed: bool
    bid_qty: int
    ask_qty: int
    reason: str = ""

