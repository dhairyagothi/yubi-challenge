# MarketMind — Adaptive Adversarial Market-Making Agent

- Candidate Name: Dhairya Gothi
- Institution & Roll Identifier: VIT Bhopal University | 23BCE10225
- GitHub Repository Link: https://github.com/dhairyagothi/yubi-challenge
- Target Commit Hash: fd2d768d10508dae71e592495d96af5f8f688116

MarketMind is a deterministic, exchange-neutral market-making system for Yubi Engineering Campus Challenge — Problem 3. It estimates fair value, quotes both sides of a market, manages inventory, detects adverse selection, enforces independent risk limits, and measures execution performance.

The official Yubi exchange API, order schema, matching rules, fees, and scoring protocol were not provided. The repository therefore includes a complete local simulator. Its results are not presented as live Yubi performance. `SimulatedExchange` is the integration seam for the official adapter.

## System overview

```mermaid
flowchart LR
    MD[Market data] --> OB[Order book]
    OB --> MI[Market intelligence]
    MI --> FV[Fair-value engine]
    FV --> S[Adaptive strategy]
    S --> R{Independent risk gate}
    R -->|approved| E[Execution manager]
    R -->|rejected| K[Cancel or kill switch]
    E --> X[Matching exchange]
    X --> F[Fills and order events]
    F --> P[Inventory and P&L ledger]
    P --> MI
```

The loop is deterministic and explainable. Every quote is based on observable market features, current inventory, risk state, and bounded parameters.

## Architecture

| Layer | Responsibility | Main implementation |
|---|---|---|
| Market data | Normalize best bid/ask, depth, last trade, and time step | `OrderBook`, `MarketAnalytics` |
| Fair value | Combine microprice, imbalance, OFI, momentum, volatility, toxicity | `FairValueEngine` |
| Strategy | Generate tick-rounded bid/ask prices and dynamic quantities | `AdaptiveMarketMaker` |
| Inventory | Track position capacity and prevent exposure breaches | `InventoryManager` |
| Risk | Authorize or reject every proposed quote | `RiskManager` |
| Execution | Submit, cancel, deduplicate, reconcile orders | `ExecutionManager` |
| Exchange | Price-time matching, partial fills, adversarial flow | `SimulatedExchange`, `PriceTimeOrderBook` |
| Analytics | Fees, realized/unrealized P&L, drawdown, fill rate, markouts | `PerformanceLedger`, `MarketAnalytics` |
| Research | Replay, optimization, strategy comparisons | `Backtester`, `optimizer.py`, `benchmark.py` |
| Operations | Health checks and bounded event logging | `HealthMonitor` |

```mermaid
graph TD
    A[MarketMindAgent] --> B[FairValueEngine]
    A --> C[AdaptiveMarketMaker]
    A --> D[RiskManager]
    A --> E[ExecutionManager]
    E --> F[SimulatedExchange]
    F --> G[PriceTimeOrderBook]
    F --> H[Adversarial traders]
    F --> I[Fill events]
    I --> J[PerformanceLedger]
    J --> A
```

## Agent decision process

### Market intelligence

For best bid `B`, best ask `A`, bid depth `Qb`, and ask depth `Qa`:

```text
midprice    = (B + A) / 2
microprice  = (A × Qb + B × Qa) / (Qb + Qa)
imbalance   = (Qb - Qa) / (Qb + Qa)
```

`MarketAnalytics` tracks rolling log-return volatility, order-flow imbalance, recent trade direction, and post-fill markouts. Toxicity rises when fills are followed by unfavorable fair-value movement.

### Fair value

`FairValueEngine` combines microprice with depth pressure and short-term momentum. It emits estimated fair value, confidence, momentum, and a regime: `normal`, `volatile`, `toxic`, or `extreme`.

### Adaptive quoting

The strategy computes:

```text
reservation = fair_value + order_flow_adjustment - inventory_skew
half_spread = base_half_spread
              + volatility_multiplier × volatility
              + toxicity_multiplier × toxicity
```

Long inventory shifts quotes downward and increases sell-side pressure. Near position limits, the risk engine reduces or blocks the inventory-increasing side. Extreme volatility suppresses new quotes.

```mermaid
sequenceDiagram
    participant M as Market state
    participant F as Fair value
    participant S as Strategy
    participant R as Risk manager
    participant X as Exchange
    M->>F: mid, microprice, imbalance, OFI
    F-->>S: value, confidence, regime
    S->>S: inventory skew and dynamic spread
    S->>R: proposed prices and quantities
    R-->>S: approved, reduced, or rejected
    S->>X: submit or replace orders
    X-->>M: fills and updated state
```

## Execution correctness

The local exchange uses price-time priority. At equal prices, the lower `created_seq` order is matched first. Partial fills decrement `remaining` and preserve the order until the residual quantity is cancelled or filled.

```mermaid
stateDiagram-v2
    [*] --> NEW
    NEW --> OPEN: accepted
    NEW --> REJECTED: duplicate or invalid
    OPEN --> PARTIALLY_FILLED: partial execution
    PARTIALLY_FILLED --> PARTIALLY_FILLED: more partial fill
    OPEN --> FILLED: full execution
    PARTIALLY_FILLED --> FILLED: residual execution
    OPEN --> CANCELLED: cancellation confirmed
    PARTIALLY_FILLED --> CANCELLED: residual cancelled
```

Execution supports duplicate client-order detection, explicit cancellation, active-order reconciliation, and a clear adapter boundary for exchange acknowledgements and cancellation races.

## Adversarial participants

All simulated participants use the exchange book:

- Noise trader: random side and order flow.
- Momentum trader: follows recent directional movement.
- Informed trader: trades aggressively when pressure implies stale quotes.
- Liquidity manipulator: creates and periodically cancels misleading liquidity.
- Competitor market maker: posts competing liquidity near the reference price.

These agents are synthetic stress scenarios, not claims about actual Yubi opponents.

## Risk controls

Risk is enforced after strategy generation and before order submission:

- maximum inventory and order size;
- maximum open orders;
- maximum loss and drawdown;
- stale-market rejection;
- invalid-quote rejection;
- emergency kill switch.

The kill switch rejects future risk-taking quotes and the replacement path cancels active MarketMind orders.

## Metrics

The performance ledger reports gross and net P&L, realized and unrealized P&L, transaction fees, mark-to-market equity, maximum drawdown from a 10,000-unit starting baseline, quantity-based fill rate, ending inventory, spread capture, toxicity, and adverse-selection markouts.

## Research and benchmarking

Run a standard simulation:

```bash
python src/main.py --steps 1000 --seed 7
```

Compare fixed-spread, inventory-aware, and adaptive strategies:

```bash
python src/benchmark.py --seeds 100 --steps 50
```

Run bounded parameter search:

```bash
python -c "import sys; sys.path.insert(0, 'src'); from optimizer import grid_search; from backtester import Scenario; print(grid_search([Scenario('train-a', 100, 1), Scenario('train-b', 100, 2)])[:3])"
```

Use separate training and unseen evaluation scenarios before selecting tournament parameters. All included results are synthetic.

## Verification

```bash
pytest -q
python -m compileall -q src tests experiments
```

The 15-test suite covers microprice, price-time priority, partial fills, cancellation, reconciliation, duplicate orders, inventory/loss/drawdown/stale limits, kill switch, volatility/toxicity response, fees, fair-value signals, and replay execution.

## Docker submission routine

The required one-command routine is:

```bash
docker build --pull -t marketmind:0.1.0 . && docker run --rm marketmind:0.1.0
```

The image pins Python `3.11.9`, pip `24.3.1`, setuptools `75.1.0`, wheel `0.45.0`, and pytest `8.3.3`. Container tests:

```bash
docker run --rm --entrypoint pytest marketmind:0.1.0 -q
```

Docker Compose:

```bash
docker compose up --build --abort-on-container-exit
```

## Repository layout

```text
MarketMind-yubi/
├── README.md
├── SUBMISSION.md
├── Dockerfile
├── docker-compose.yml
├── Makefile
├── pyproject.toml
├── src/
│   ├── agent.py, adversaries.py, analytics.py
│   ├── backtester.py, benchmark.py, config.py
│   ├── exchange.py, execution.py, fair_value.py
│   ├── inventory.py, models.py, monitoring.py
│   ├── optimizer.py, orderbook.py, risk.py
│   ├── simulator.py, strategy.py, tournament.py
└── tests/test_marketmind.py
```

## Yubi integration boundary

The remaining tournament-specific work is to replace `SimulatedExchange` with the official Yubi adapter after receiving market-data schemas, sequencing rules, order types, cancellation semantics, authentication, rate limits, fees, tick/lot sizes, position limits, scoring, persistence, and reconnection requirements.

Until those details are available, all performance numbers are explicitly simulator results and not verified live-market or tournament results.
