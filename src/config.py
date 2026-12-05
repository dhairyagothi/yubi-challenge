from dataclasses import dataclass


@dataclass(frozen=True)
class MarketMindConfig:
    tick_size: float = 0.01
    fee_rate: float = 0.0005
    max_inventory: int = 100
    max_order_size: int = 20
    base_half_spread: float = 0.25
    volatility_multiplier: float = 8.0
    toxicity_multiplier: float = 0.35
    quote_refresh_steps: int = 1

