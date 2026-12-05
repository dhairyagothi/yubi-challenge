import argparse
from statistics import mean, median

from simulator import MarketMind
from strategy import AdaptiveMarketMaker, FixedSpreadMarketMaker, InventoryAwareMarketMaker


def benchmark(seeds: int = 100, steps: int = 1000) -> None:
    strategies = {
        "fixed": FixedSpreadMarketMaker(),
        "inventory": InventoryAwareMarketMaker(),
        "adaptive": AdaptiveMarketMaker(),
    }
    for name, strategy in strategies.items():
        results = [MarketMind(seed, strategy=strategy).run(steps) for seed in range(seeds)]
        pnls = [r.pnl for r in results]
        drawdowns = [r.max_drawdown for r in results]
        print(f"{name:10} mean={mean(pnls):8.2f} median={median(pnls):8.2f} worst={min(pnls):8.2f} drawdown={mean(drawdowns):.2%} fill={mean(r.fill_rate for r in results):.2%}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, default=100)
    parser.add_argument("--steps", type=int, default=1000)
    args = parser.parse_args()
    benchmark(args.seeds, args.steps)
