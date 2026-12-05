import argparse

from simulator import MarketMind


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the MarketMind market-making simulator")
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    result = MarketMind(seed=args.seed).run(args.steps)
    print(f"MarketMind v0.1.0 | steps={result.steps} executions={result.executions} quantity={result.quantity}")
    print(f"inventory={result.inventory} pnl={result.pnl:.2f} max_drawdown={result.max_drawdown:.2%} fill_rate={result.fill_rate:.2%} fees={result.fees:.2f}")


if __name__ == "__main__":
    main()

