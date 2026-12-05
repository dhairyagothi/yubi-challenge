from dataclasses import dataclass

from backtester import Scenario
from simulator import MarketMind, RunResult
from strategy import AdaptiveMarketMaker, FixedSpreadMarketMaker, InventoryAwareMarketMaker


@dataclass(frozen=True)
class CompetitorResult:
    name: str
    result: RunResult


class TournamentSimulator:
    """Deterministic tournament harness for comparable independent agents.

    The exchange adapter is shared in production; this harness keeps each
    competitor's portfolio isolated so strategy comparisons remain fair.
    """

    def run(self, scenario: Scenario) -> list[CompetitorResult]:
        competitors = (("marketmind", AdaptiveMarketMaker()), ("fixed", FixedSpreadMarketMaker()), ("inventory", InventoryAwareMarketMaker()))
        return [CompetitorResult(name, MarketMind(seed=scenario.seed, strategy=strategy).run(scenario.steps)) for name, strategy in competitors]

