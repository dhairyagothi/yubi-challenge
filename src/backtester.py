from dataclasses import dataclass

from risk import RiskLimits
from simulator import MarketMind, RunResult
from strategy import AdaptiveMarketMaker


@dataclass(frozen=True)
class Scenario:
    name: str
    steps: int = 1000
    seed: int = 7


class Backtester:
    def __init__(self, limits: RiskLimits | None = None) -> None:
        self.limits = limits

    def run(self, scenario: Scenario, strategy: AdaptiveMarketMaker | None = None) -> RunResult:
        return MarketMind(seed=scenario.seed, limits=self.limits, strategy=strategy).run(scenario.steps)

    def replay(self, scenarios: list[Scenario]) -> list[RunResult]:
        return [self.run(scenario) for scenario in scenarios]

