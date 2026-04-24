"""Unit tests for Percolate core algorithms and models."""

import pytest
import numpy as np

from percolate.models import (
    FinancialEdge,
    FinancialNetwork,
    FinancialNode,
    NodeType,
    ShockScenario,
)
from percolate.core import PercolationEngine


# ---------------------------------------------------------------------------
# Model tests
# ---------------------------------------------------------------------------

def test_node_creation():
    node = FinancialNode(id="chk1", name="Checking", node_type=NodeType.CHECKING, value=5000)
    assert node.id == "chk1"
    assert node.value == 5000
    assert node.capacity == 5000


def test_node_empty_id_raises():
    with pytest.raises(ValueError):
        FinancialNode(id="", name="X", node_type=NodeType.ASSET)


def test_edge_liquidity_validation():
    with pytest.raises(ValueError):
        FinancialEdge(source="a", target="b", liquidity=1.5)


def test_network_add_remove_node():
    net = FinancialNetwork()
    n = FinancialNode(id="a", name="A", node_type=NodeType.SAVINGS, value=100)
    net.add_node(n)
    assert "a" in net.nodes
    net.remove_node("a")
    assert "a" not in net.nodes


def test_network_get_neighbors():
    net = FinancialNetwork()
    net.add_node(FinancialNode(id="a", name="A", node_type=NodeType.SAVINGS, value=100))
    net.add_node(FinancialNode(id="b", name="B", node_type=NodeType.SAVINGS, value=100))
    net.add_edge(FinancialEdge(source="a", target="b", liquidity=0.8))
    assert net.get_neighbors("a") == ["b"]


def test_network_copy():
    net = FinancialNetwork()
    net.add_node(FinancialNode(id="a", name="A", node_type=NodeType.SAVINGS, value=100))
    net.add_edge(FinancialEdge(source="a", target="b", liquidity=0.5))
    net.monthly_expenses = 2000
    cp = net.copy()
    assert cp.nodes["a"].value == 100
    assert cp.monthly_expenses == 2000
    assert len(cp.edges) == 1


def test_shock_scenario_defaults():
    s = ShockScenario(name="Test", amount=100)
    assert s.target_nodes == []


# ---------------------------------------------------------------------------
# PercolationEngine tests
# ---------------------------------------------------------------------------

def test_spanning_cluster_empty_network():
    net = FinancialNetwork()
    engine = PercolationEngine(net)
    assert engine.has_spanning_cluster() is False


def test_spanning_cluster_single_income_sufficient():
    net = FinancialNetwork(monthly_expenses=1000)
    net.add_node(FinancialNode(id="job", name="Job", node_type=NodeType.INCOME, value=0, monthly_inflow=2000))
    engine = PercolationEngine(net)
    assert engine.has_spanning_cluster() is True


def test_spanning_cluster_insufficient():
    net = FinancialNetwork(monthly_expenses=5000)
    net.add_node(FinancialNode(id="job", name="Job", node_type=NodeType.INCOME, value=0, monthly_inflow=1000))
    engine = PercolationEngine(net)
    assert engine.has_spanning_cluster() is False


def test_spanning_cluster_through_connection():
    net = FinancialNetwork(monthly_expenses=2000)
    net.add_node(FinancialNode(id="job", name="Job", node_type=NodeType.INCOME, value=0, monthly_inflow=3000))
    net.add_node(FinancialNode(id="chk", name="Checking", node_type=NodeType.CHECKING, value=1000))
    net.add_edge(FinancialEdge(source="job", target="chk", liquidity=1.0))
    engine = PercolationEngine(net)
    assert engine.has_spanning_cluster() is True


def test_spanning_cluster_nodes():
    net = FinancialNetwork(monthly_expenses=500)
    net.add_node(FinancialNode(id="inc", name="Income", node_type=NodeType.INCOME, value=0, monthly_inflow=1000))
    net.add_node(FinancialNode(id="sav", name="Savings", node_type=NodeType.SAVINGS, value=200))
    net.add_edge(FinancialEdge(source="inc", target="sav", liquidity=1.0))
    engine = PercolationEngine(net)
    span = engine.spanning_cluster_nodes()
    assert "inc" in span
    assert "sav" in span


def test_estimate_pc_trivial():
    net = FinancialNetwork(monthly_expenses=0)
    net.add_node(FinancialNode(id="a", name="A", node_type=NodeType.INCOME, value=0, monthly_inflow=1))
    engine = PercolationEngine(net)
    pc = engine.estimate_pc(n_trials=10)
    assert pc == 1.0


def test_estimate_pc_empty():
    net = FinancialNetwork()
    engine = PercolationEngine(net)
    assert engine.estimate_pc() == 0.0


def test_articulation_points_simple_line():
    net = FinancialNetwork()
    for nid in ["a", "b", "c"]:
        net.add_node(FinancialNode(id=nid, name=nid.upper(), node_type=NodeType.SAVINGS, value=100))
    net.add_edge(FinancialEdge("a", "b", liquidity=1.0))
    net.add_edge(FinancialEdge("b", "c", liquidity=1.0))
    engine = PercolationEngine(net)
    aps = engine.articulation_points()
    assert "b" in aps


def test_articulation_points_cycle():
    net = FinancialNetwork()
    for nid in ["a", "b", "c"]:
        net.add_node(FinancialNode(id=nid, name=nid.upper(), node_type=NodeType.SAVINGS, value=100))
    net.add_edge(FinancialEdge("a", "b", liquidity=1.0))
    net.add_edge(FinancialEdge("b", "c", liquidity=1.0))
    net.add_edge(FinancialEdge("c", "a", liquidity=1.0))
    engine = PercolationEngine(net)
    aps = engine.articulation_points()
    assert "b" not in aps


def test_articulation_points_empty():
    net = FinancialNetwork()
    engine = PercolationEngine(net)
    assert engine.articulation_points() == []


def test_simulate_shock_breaks_node():
    net = FinancialNetwork(monthly_expenses=0)
    net.add_node(FinancialNode(id="sav", name="Savings", node_type=NodeType.SAVINGS, value=500))
    engine = PercolationEngine(net)
    scenario = ShockScenario(name="Drain", amount=600, target_nodes=["sav"])
    result = engine.simulate_shock(scenario)
    assert "sav" in result["broken_nodes"]
    assert result["post_shock_metrics"]["nodes_remaining"] == 0


def test_simulate_shock_no_target():
    net = FinancialNetwork(monthly_expenses=0)
    net.add_node(FinancialNode(id="sav", name="Savings", node_type=NodeType.SAVINGS, value=1000))
    engine = PercolationEngine(net)
    scenario = ShockScenario(name="None", amount=0)
    result = engine.simulate_shock(scenario)
    assert result["survived"] is True


def test_conductivity_empty():
    net = FinancialNetwork()
    engine = PercolationEngine(net)
    assert engine.conductivity() == 0.0


def test_conductivity_single_node():
    net = FinancialNetwork()
    net.add_node(FinancialNode(id="a", name="A", node_type=NodeType.SAVINGS, value=100))
    engine = PercolationEngine(net)
    assert engine.conductivity() == 1.0


def test_conductivity_two_connected():
    net = FinancialNetwork()
    net.add_node(FinancialNode(id="a", name="A", node_type=NodeType.SAVINGS, value=100))
    net.add_node(FinancialNode(id="b", name="B", node_type=NodeType.SAVINGS, value=100))
    net.add_edge(FinancialEdge("a", "b", liquidity=1.0, capacity=100))
    engine = PercolationEngine(net)
    cond = engine.conductivity()
    assert cond > 0.0


def test_resilience_score_range():
    net = FinancialNetwork(monthly_expenses=100)
    net.add_node(FinancialNode(id="inc", name="Job", node_type=NodeType.INCOME, value=0, monthly_inflow=200))
    engine = PercolationEngine(net)
    score = engine.resilience_score()
    assert 0.0 <= score["overall"] <= 100.0


def test_resilience_score_has_keys():
    net = FinancialNetwork()
    engine = PercolationEngine(net)
    score = engine.resilience_score()
    for key in ["overall", "pc_score", "conductivity_score", "articulation_penalty",
                "spanning_bonus", "coverage_bonus", "has_spanning_cluster",
                "articulation_points", "pc", "conductivity"]:
        assert key in score


def test_recommendations_critical():
    net = FinancialNetwork(monthly_expenses=5000)
    engine = PercolationEngine(net)
    recs = engine.recommendations()
    assert any("CRITICAL" in r for r in recs)


def test_recommendations_diverse():
    net = FinancialNetwork(monthly_expenses=100)
    net.add_node(FinancialNode(id="inc", name="Job", node_type=NodeType.INCOME, value=0, monthly_inflow=200))
    net.add_node(FinancialNode(id="sav", name="Savings", node_type=NodeType.SAVINGS, value=5000))
    net.add_edge(FinancialEdge("inc", "sav", liquidity=1.0))
    engine = PercolationEngine(net)
    recs = engine.recommendations()
    assert len(recs) >= 1


def test_subnetwork_preserves_expenses():
    net = FinancialNetwork(monthly_expenses=3000)
    net.add_node(FinancialNode(id="a", name="A", node_type=NodeType.SAVINGS, value=100))
    net.add_node(FinancialNode(id="b", name="B", node_type=NodeType.SAVINGS, value=200))
    engine = PercolationEngine(net)
    sub = engine._subnetwork(net, {"a"})
    assert sub.monthly_expenses == 3000
    assert "a" in sub.nodes
    assert "b" not in sub.nodes


def test_bfs_reachable():
    net = FinancialNetwork()
    for nid in ["a", "b", "c", "d"]:
        net.add_node(FinancialNode(id=nid, name=nid.upper(), node_type=NodeType.SAVINGS, value=100))
    net.add_edge(FinancialEdge("a", "b", liquidity=1.0))
    net.add_edge(FinancialEdge("b", "c", liquidity=1.0))
    engine = PercolationEngine(net)
    adj = engine._adjacency()
    reach = engine._bfs_reachable("a", adj)
    assert reach == {"a", "b", "c"}
    assert "d" not in reach


def test_connected_components():
    net = FinancialNetwork()
    for nid in ["a", "b", "c", "d"]:
        net.add_node(FinancialNode(id=nid, name=nid.upper(), node_type=NodeType.SAVINGS, value=100))
    net.add_edge(FinancialEdge("a", "b", liquidity=1.0))
    net.add_edge(FinancialEdge("c", "d", liquidity=1.0))
    engine = PercolationEngine(net)
    comps = engine._connected_components(engine._adjacency())
    assert len(comps) == 2
    assert {"a", "b"} in comps
    assert {"c", "d"} in comps
