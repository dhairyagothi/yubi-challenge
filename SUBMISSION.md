# Problem 3 — Adversarial Market-Making Agent

- Candidate Name: Dhairya Gothi
- Institution & Roll Identifier: VIT Bhopal University | 23BCE10225
- GitHub Repository Link: https://github.com/dhairyagothi/yubi-challenge
- Target Commit Hash: fd2d768d10508dae71e592495d96af5f8f688116

## 1. Problem Definition

MarketMind continuously provides two-sided liquidity while controlling inventory, adverse selection, fees, and execution risk. It is a self-contained simulator because the official Yubi exchange protocol was not provided.

## 2. Solution Approach

The agent observes a normalized order book, estimates fair value from microprice, imbalance, OFI, momentum, volatility, and toxicity, then generates inventory-skewed quotes. Risk independently approves quantities before execution. The exchange adapter handles price-time priority, partial fills, cancellations, replacement, and reconciliation. Named adversaries submit taker or resting orders through the same simulated book.

## 3. User Interface Design

The submission is a command-line trading engine. It reports executions, quantity, inventory, net P&L, fees, drawdown, and fill rate. A dashboard is intentionally deferred until the official protocol is known.

## 4. System Architecture & Technical Approach

The system uses Python dataclasses, bounded deques for rolling features, and deterministic seeded simulation. Quote prices are tick-rounded. The matching engine consumes best prices and oldest sequence numbers first. The strategy widens spreads with volatility/toxicity and skews its reservation price against inventory. The Docker image pins the interpreter and build/runtime dependencies.

## 5. Invariants, Concurrency & Edge Conditions

Tests cover inventory and order-size ceilings, stale data, loss and drawdown limits, kill-switch behavior, duplicate client orders, price-time priority, partial fills, cancellation, reconciliation, volatility/toxicity response, fee accounting, fair-value signals, and replay. Fill callbacks are idempotent at the exchange-order boundary and only MarketMind-owned maker fills affect its ledger.

## 6. Empirical Benchmarks & Performance Metrics

The standard run is 1,000 steps with seed 7. The latest host run produced 484 executions, 1,649 units, -1 inventory, +465.84 net P&L after 83.36 fees, and 0.42% maximum drawdown. A 100-seed × 50-step synthetic benchmark produced adaptive mean P&L 31.57 versus 28.66 fixed-spread and 23.25 inventory-aware. Results are simulator-only, not tournament claims.

## 7. Trade-Off Analysis & Scalability Limits

The deterministic in-memory book favors auditability and reproducibility over persistence. At 10× event volume, Python-level scanning and repeated quote replacement are the bottlenecks; the remediation is indexed price levels, event batching, bounded replay storage, and an async exchange adapter. The official API may change order semantics, fees, and scoring.

## 8. AI Assistance Audit Log

AI assistance was used to draft and review the implementation. A generated simulator initially retained cancelled and filled orders in the book, causing benchmark runtime to grow sharply with each step; profiling and a stopped benchmark exposed the issue. The fix prunes inactive book records while preserving exchange lifecycle state. A separate drawdown calculation initially used a zero-start equity denominator and produced nonsensical percentages; it was corrected to use a 10,000-unit starting equity baseline and covered by simulation verification.


