from dataclasses import dataclass

from models import MarketState


@dataclass(frozen=True)
class FairValueSignal:
    value: float
    confidence: float
    regime: str
    momentum: float


class FairValueEngine:
    """Deterministic fair-value estimator using only observable book features."""

    def __init__(self, smoothing: float = 0.35, imbalance_weight: float = 0.25) -> None:
        self.smoothing = smoothing
        self.imbalance_weight = imbalance_weight
        self.previous: float | None = None

    def estimate(self, state: MarketState) -> FairValueSignal:
        momentum = 0.0 if self.previous is None else state.mid - self.previous
        self.previous = state.mid
        depth_signal = state.imbalance * max(state.best_ask - state.best_bid, 0.01)
        raw = state.microprice + self.imbalance_weight * depth_signal + 0.15 * momentum
        value = raw if self.previous is None else (1 - self.smoothing) * state.microprice + self.smoothing * raw
        stress = state.volatility + state.toxicity
        regime = "extreme" if state.volatility > 0.02 else "toxic" if state.toxicity > 0.5 else "volatile" if state.volatility > 0.005 else "normal"
        confidence = max(0.0, min(1.0, 1.0 - 8.0 * stress))
        return FairValueSignal(value, confidence, regime, momentum)

