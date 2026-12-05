from dataclasses import dataclass
from itertools import product

from backtester import Backtester, Scenario
from strategy import AdaptiveMarketMaker


@dataclass(frozen=True)
class ParameterResult:
    base_half_spread: float
    risk_aversion: float
    mean_pnl: float


def grid_search(scenarios: list[Scenario], spreads: tuple[float, ...] = (0.20, 0.25, 0.30), risk_aversions: tuple[float, ...] = (0.01, 0.02, 0.04)) -> list[ParameterResult]:
    backtester = Backtester()
    results = []
    for spread, risk in product(spreads, risk_aversions):
        runs = [backtester.run(s, AdaptiveMarketMaker(base_half_spread=spread, risk_aversion=risk)) for s in scenarios]
        results.append(ParameterResult(spread, risk, sum(r.pnl for r in runs) / len(runs)))
    return sorted(results, key=lambda result: result.mean_pnl, reverse=True)

