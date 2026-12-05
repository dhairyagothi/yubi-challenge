from analytics import MarketAnalytics, PerformanceLedger
from backtester import Backtester, Scenario
from fair_value import FairValueEngine
from inventory import InventoryManager
from models import Order, OrderStatus, Quote, Side
from orderbook import OrderBook, PriceTimeOrderBook
from risk import RiskLimits, RiskManager
from simulator import MarketMind
from strategy import AdaptiveMarketMaker


def test_microprice_weights_bid_depth():
    book = OrderBook()
    book.set_level(Side.BUY, 99, 120)
    book.set_level(Side.SELL, 101, 100)
    assert round(book.microprice(), 4) == 100.0909


def test_orderbook_removes_zero_levels():
    book = OrderBook()
    book.set_level(Side.BUY, 99, 3)
    book.set_level(Side.BUY, 99, 0)
    assert book.best(Side.BUY) == (0.0, 0)


def test_risk_caps_size_and_inventory_direction():
    risk = RiskManager(RiskLimits(max_inventory=10, max_order_size=4))
    decision = risk.authorize(Quote(99, 101, 20, 20), inventory=8, pnl=0)
    assert (decision.bid_qty, decision.ask_qty) == (2, 4)


def test_kill_switch_blocks_orders():
    risk = RiskManager()
    risk.kill()
    assert not risk.authorize(Quote(99, 101, 1, 1), 0, 0).allowed


def test_strategy_skews_quotes_for_long_inventory():
    book = OrderBook()
    book.set_level(Side.BUY, 99, 10)
    book.set_level(Side.SELL, 101, 10)
    state = MarketAnalytics().observe(book, 0, 100)
    strategy = AdaptiveMarketMaker()
    quote = strategy.quote(state, inventory=50, max_inventory=100)
    assert quote.ask < 101.0


def test_simulator_runs_and_respects_inventory_limit():
    result = MarketMind(seed=3, limits=RiskLimits(max_inventory=20)).run(150)
    assert result.steps == 150
    assert abs(result.inventory) <= 20
    assert result.quantity >= 0


def test_price_time_priority_and_partial_fill():
    book = PriceTimeOrderBook()
    first = book.submit(Order("a", Side.BUY, 100, 5, 5, client_id="a"))
    second = book.submit(Order("b", Side.BUY, 100, 5, 5, client_id="b"))
    fills = book.aggressive(Side.SELL, 100, 7, 1)
    assert [f.order_id for f in fills] == ["a", "b"]
    assert first.status is OrderStatus.FILLED
    assert second.status is OrderStatus.PARTIALLY_FILLED and second.remaining == 3


def test_cancelled_order_cannot_fill_and_reconcile():
    book = PriceTimeOrderBook()
    order = book.submit(Order("a", Side.BUY, 100, 5, 5, client_id="a"))
    assert book.cancel("a")
    assert book.aggressive(Side.SELL, 100, 5, 1) == []
    assert not book.reconcile([order])


def test_duplicate_client_order_is_rejected():
    book = PriceTimeOrderBook()
    book.submit(Order("a", Side.BUY, 100, 1, 1, client_id="same"))
    duplicate = book.submit(Order("b", Side.BUY, 99, 1, 1, client_id="same"))
    assert duplicate.status is OrderStatus.REJECTED


def test_risk_blocks_stale_loss_and_drawdown():
    risk = RiskManager(RiskLimits(max_loss=10, max_drawdown=0.05))
    assert risk.authorize(Quote(99, 101, 1, 1), 0, 0, step_age=4).reason == "stale_market"
    assert risk.authorize(Quote(99, 101, 1, 1), 0, -11).reason == "loss_limit"
    risk = RiskManager(RiskLimits(max_drawdown=0.05))
    assert risk.authorize(Quote(99, 101, 1, 1), 0, 0, drawdown=0.06).reason == "drawdown_limit"


def test_high_volatility_widens_or_suppresses_and_toxicity_reduces_size():
    book = OrderBook()
    book.set_level(Side.BUY, 99, 10)
    book.set_level(Side.SELL, 101, 10)
    low = MarketAnalytics().observe(book, 0, 100)
    strategy = AdaptiveMarketMaker()
    normal = strategy.quote(low, 0, 100)
    high = low.__class__(low.step, low.best_bid, low.best_ask, low.bid_depth, low.ask_depth, low.last_price, low.mid, low.microprice, 0.01, low.imbalance, low.ofi, 0.8)
    stressed = strategy.quote(high, 0, 100)
    assert stressed.ask - stressed.bid >= normal.ask - normal.bid
    assert stressed.bid_qty < normal.bid_qty


def test_fees_reduce_net_pnl():
    ledger = PerformanceLedger(fee_rate=0.01)
    ledger.record_fill(type("F", (), {"quantity": 1, "price": 100, "side": Side.BUY})())
    ledger.record_fill(type("F", (), {"quantity": 1, "price": 101, "side": Side.SELL})())
    assert ledger.fees == 2.01
    assert round(ledger.mark_to_market(101)[2], 2) == -1.01


def test_fair_value_engine_reports_signal_and_regime():
    book = OrderBook()
    book.set_level(Side.BUY, 99, 30)
    book.set_level(Side.SELL, 101, 10)
    state = MarketAnalytics().observe(book, 0, 100)
    signal = FairValueEngine().estimate(state)
    assert signal.value > state.mid
    assert signal.regime == "normal"
    assert 0 <= signal.confidence <= 1


def test_inventory_manager_enforces_capacity():
    inventory = InventoryManager(max_inventory=5, inventory=4)
    assert inventory.capacity("buy") == 1
    assert not inventory.can_submit("buy", 2)
    inventory.apply("sell", 2)
    assert inventory.inventory == 2


def test_backtester_replays_scenario():
    result = Backtester().run(Scenario("smoke", steps=10, seed=2))
    assert result.steps == 10

