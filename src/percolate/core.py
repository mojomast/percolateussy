"""Core percolation algorithms for financial resilience."""

from __future__ import annotations

import random
from typing import Optional

import numpy as np

from percolate.models import FinancialEdge, FinancialNetwork, FinancialNode, NodeType, ShockScenario


class PercolationEngine:
    """Engine for percolation theory computations on a financial network."""

    def __init__(self, network: FinancialNetwork, rng_seed: Optional[int] = None):
        self.network = network
        self.rng = random.Random(rng_seed)
        self._np_rng = np.random.default_rng(rng_seed)

    # ------------------------------------------------------------------
    # Graph helpers
    # ------------------------------------------------------------------

    def _adjacency(self, network: Optional[FinancialNetwork] = None) -> dict[str, list[str]]:
        net = network or self.network
        adj: dict[str, list[str]] = {nid: [] for nid in net.nodes}
        for e in net.edges:
            if e.source in adj and e.target in adj:
                adj[e.source].append(e.target)
                adj[e.target].append(e.source)
        return adj

    def _connected_components(self, adj: dict[str, list[str]]) -> list[set[str]]:
        visited: set[str] = set()
        components: list[set[str]] = []
        for node in adj:
            if node in visited:
                continue
            stack = [node]
            comp: set[str] = set()
            while stack:
                cur = stack.pop()
                if cur in visited:
                    continue
                visited.add(cur)
                comp.add(cur)
                for nbr in adj[cur]:
                    if nbr not in visited:
                        stack.append(nbr)
            components.append(comp)
        return components

    def _bfs_reachable(self, start: str, adj: dict[str, list[str]]) -> set[str]:
        visited = {start}
        queue = [start]
        while queue:
            cur = queue.pop(0)
            for nbr in adj[cur]:
                if nbr not in visited:
                    visited.add(nbr)
                    queue.append(nbr)
        return visited

    # ------------------------------------------------------------------
    # Spanning cluster
    # ------------------------------------------------------------------

    def has_spanning_cluster(self, network: Optional[FinancialNetwork] = None) -> bool:
        """True if there is a path from any income node to sufficient liquid assets
        to cover at least one month of expenses.
        """
        net = network or self.network
        if not net.nodes:
            return False

        income_nodes = [n for n in net.nodes.values() if n.node_type == NodeType.INCOME]
        if not income_nodes:
            # Without explicit income, any node with positive inflow counts
            income_nodes = [n for n in net.nodes.values() if n.monthly_inflow > 0]

        if not income_nodes:
            # Degenerate: check if total liquid value >= expenses
            total = sum(n.value for n in net.nodes.values())
            return total >= net.monthly_expenses

        adj = self._adjacency(net)
        reachable_assets: set[str] = set()
        for inc in income_nodes:
            reachable_assets |= self._bfs_reachable(inc.id, adj)

        total_liquid = sum(
            (net.nodes[nid].value + net.nodes[nid].monthly_inflow)
            for nid in reachable_assets
            if nid in net.nodes
        )
        return total_liquid >= net.monthly_expenses

    def spanning_cluster_nodes(self, network: Optional[FinancialNetwork] = None) -> set[str]:
        """Return the set of nodes in the spanning cluster."""
        net = network or self.network
        if not net.nodes:
            return set()

        income_nodes = [n for n in net.nodes.values() if n.node_type == NodeType.INCOME]
        if not income_nodes:
            income_nodes = [n for n in net.nodes.values() if n.monthly_inflow > 0]

        if not income_nodes:
            # Return all nodes if no income defined
            return set(net.nodes.keys())

        adj = self._adjacency(net)
        reachable: set[str] = set()
        for inc in income_nodes:
            reachable |= self._bfs_reachable(inc.id, adj)
        return reachable

    # ------------------------------------------------------------------
    # Percolation threshold p_c (Monte Carlo)
    # ------------------------------------------------------------------

    def estimate_pc(
        self,
        n_trials: int = 200,
        network: Optional[FinancialNetwork] = None,
    ) -> float:
        """Estimate critical occupancy p_c via Monte Carlo site removal.

        Returns the average fraction of nodes that must remain for the
        spanning cluster to survive.
        """
        net = network or self.network
        node_ids = list(net.nodes.keys())
        n_nodes = len(node_ids)
        if n_nodes == 0:
            return 0.0
        if n_nodes == 1:
            return 1.0 if self.has_spanning_cluster(net) else 0.0

        thresholds = []
        for _ in range(n_trials):
            shuffled = node_ids[:]
            self.rng.shuffle(shuffled)
            # Binary search for the break point
            lo, hi = 0, n_nodes
            while lo < hi:
                mid = (lo + hi) // 2
                keep = set(shuffled[mid:])
                sub = self._subnetwork(net, keep)
                if self.has_spanning_cluster(sub):
                    lo = mid + 1
                else:
                    hi = mid
            # At break point, lo-1 nodes remain and it works, lo nodes removed breaks it
            # Actually lo is the first index where it breaks
            frac = (n_nodes - lo) / n_nodes
            thresholds.append(frac)

        return float(np.mean(thresholds))

    def _subnetwork(self, net: FinancialNetwork, node_ids: set[str]) -> FinancialNetwork:
        sub = FinancialNetwork(
            nodes={nid: net.nodes[nid] for nid in node_ids if nid in net.nodes},
            edges=[
                e for e in net.edges
                if e.source in node_ids and e.target in node_ids
            ],
            monthly_expenses=net.monthly_expenses,
            name=net.name,
        )
        return sub

    # ------------------------------------------------------------------
    # Articulation points (Tarjan)
    # ------------------------------------------------------------------

    def articulation_points(self, network: Optional[FinancialNetwork] = None) -> list[str]:
        """Return node IDs whose removal increases the number of connected
        components — i.e., single points of failure.
        """
        net = network or self.network
        adj = self._adjacency(net)
        if not adj:
            return []

        visited: set[str] = set()
        disc: dict[str, int] = {}
        low: dict[str, int] = {}
        parent: dict[str, Optional[str]] = {}
        ap: set[str] = set()
        time = 0

        def dfs(u: str):
            nonlocal time
            children = 0
            visited.add(u)
            disc[u] = low[u] = time
            time += 1
            for v in adj[u]:
                if v not in visited:
                    children += 1
                    parent[v] = u
                    dfs(v)
                    low[u] = min(low[u], low[v])
                    if parent[u] is None and children > 1:
                        ap.add(u)
                    if parent[u] is not None and low[v] >= disc[u]:
                        ap.add(u)
                elif v != parent[u]:
                    low[u] = min(low[u], disc[v])

        for node in adj:
            if node not in visited:
                parent[node] = None
                dfs(node)

        return sorted(ap)

    # ------------------------------------------------------------------
    # Shock propagation (invasion percolation)
    # ------------------------------------------------------------------

    def simulate_shock(
        self,
        scenario: ShockScenario,
        network: Optional[FinancialNetwork] = None,
    ) -> dict:
        """Simulate how a shock propagates through the network.

        Returns dict with broken_nodes, broken_edges, survived, and
        post_shock_metrics.
        """
        net = network or self.network
        if not net.nodes:
            return {
                "broken_nodes": [],
                "broken_edges": [],
                "survived": False,
                "post_shock_metrics": {},
            }

        # Work on a copy
        sim_net = net.copy()
        broken_nodes: list[str] = []
        broken_edges: list[tuple[str, str]] = []

        # Immediate damage to target nodes
        remaining_shock = scenario.amount
        for tid in scenario.target_nodes:
            if tid not in sim_net.nodes:
                continue
            node = sim_net.nodes[tid]
            absorb = min(node.value, remaining_shock)
            node.value -= absorb
            remaining_shock -= absorb
            if node.value <= 0:
                broken_nodes.append(tid)
                sim_net.remove_node(tid)

        # Propagate through weakest edges (invasion percolation)
        # Sort edges by liquidity ascending; low liquidity = weak bond
        edges_by_strength = sorted(
            sim_net.edges,
            key=lambda e: e.liquidity,
        )
        for edge in edges_by_strength:
            if edge.source not in sim_net.nodes or edge.target not in sim_net.nodes:
                continue
            # A shock of this magnitude can break bonds with liquidity < threshold
            threshold = remaining_shock / (sum(n.value for n in sim_net.nodes.values()) + 1e-9)
            if edge.liquidity < threshold:
                broken_edges.append((edge.source, edge.target))
                # Remove the edge
                sim_net.edges = [
                    e for e in sim_net.edges
                    if not (
                        (e.source == edge.source and e.target == edge.target)
                        or (e.source == edge.target and e.target == edge.source)
                    )
                ]

        survived = self.has_spanning_cluster(sim_net)
        post = {
            "nodes_remaining": len(sim_net.nodes),
            "total_value": sum(n.value for n in sim_net.nodes.values()),
            "spanning_cluster_size": len(self.spanning_cluster_nodes(sim_net)),
            "pc_estimate": self.estimate_pc(network=sim_net, n_trials=50) if sim_net.nodes else 0.0,
        }

        return {
            "broken_nodes": broken_nodes,
            "broken_edges": broken_edges,
            "survived": survived,
            "post_shock_metrics": post,
        }

    # ------------------------------------------------------------------
    # Conductivity / effective resistance
    # ------------------------------------------------------------------

    def conductivity(self, network: Optional[FinancialNetwork] = None) -> float:
        """Compute network conductivity as the sum of effective conductances
        between income nodes and the rest of the network.
        Uses a simplified Laplacian-based effective resistance approach.
        """
        net = network or self.network
        if not net.nodes:
            return 0.0

        node_list = list(net.nodes.keys())
        idx = {nid: i for i, nid in enumerate(node_list)}
        n = len(node_list)
        if n <= 1:
            return 1.0

        # Build weighted Laplacian L = D - W
        L = np.zeros((n, n))
        for e in net.edges:
            if e.source not in idx or e.target not in idx:
                continue
            i, j = idx[e.source], idx[e.target]
            w = e.liquidity * e.capacity if e.capacity > 0 else e.liquidity
            L[i, i] += w
            L[j, j] += w
            L[i, j] -= w
            L[j, i] -= w

        # Add small regularization for numerical stability
        L += np.eye(n) * 1e-6

        # Moore-Penrose pseudoinverse
        try:
            L_pinv = np.linalg.pinv(L)
        except np.linalg.LinAlgError:
            return 0.0

        # Sum of effective conductances = n * trace(L_pinv) - sum(L_pinv)
        # Actually for graph, total effective resistance = n * trace(L_pinv)
        # We want conductivity ~ 1 / average resistance
        trace = np.trace(L_pinv)
        if trace <= 0:
            return 0.0
        total_resistance = n * trace
        conductivity = n / (total_resistance + 1e-9)
        return float(conductivity)

    # ------------------------------------------------------------------
    # Resilience score
    # ------------------------------------------------------------------

    def resilience_score(self, network: Optional[FinancialNetwork] = None) -> dict:
        """Return a composite resilience score breakdown."""
        net = network or self.network
        pc = self.estimate_pc(n_trials=100, network=net)
        cond = self.conductivity(net)
        aps = self.articulation_points(net)
        spans = self.has_spanning_cluster(net)
        span_size = len(self.spanning_cluster_nodes(net))
        n_nodes = len(net.nodes)

        # Normalize to 0-100 scale
        pc_score = min(100.0, pc * 100.0)
        cond_score = min(100.0, cond * 50.0)
        ap_penalty = min(50.0, len(aps) * 10.0)
        span_bonus = 20.0 if spans else 0.0
        coverage = (span_size / max(1, n_nodes)) * 20.0

        total = max(0.0, pc_score + cond_score - ap_penalty + span_bonus + coverage)
        total = min(100.0, total)

        return {
            "overall": round(total, 2),
            "pc_score": round(pc_score, 2),
            "conductivity_score": round(cond_score, 2),
            "articulation_penalty": round(ap_penalty, 2),
            "spanning_bonus": round(span_bonus, 2),
            "coverage_bonus": round(coverage, 2),
            "has_spanning_cluster": spans,
            "articulation_points": aps,
            "pc": round(pc, 4),
            "conductivity": round(cond, 4),
        }

    # ------------------------------------------------------------------
    # Recommendations
    # ------------------------------------------------------------------

    def recommendations(self, network: Optional[FinancialNetwork] = None) -> list[str]:
        """Suggest improvements based on current network topology."""
        net = network or self.network
        recs: list[str] = []
        score = self.resilience_score(net)

        if not score["has_spanning_cluster"]:
            recs.append("CRITICAL: No spanning cluster — add an income source or reduce expenses.")

        if score["pc"] > 0.8:
            recs.append("Your percolation threshold is high; diversify into more smaller accounts.")
        elif score["pc"] < 0.3:
            recs.append("Your network is very dense, but concentration risk may be hidden.")

        aps = score["articulation_points"]
        if aps:
            names = [net.nodes[a].name for a in aps if a in net.nodes]
            recs.append(f"Bottleneck sites: {', '.join(names)} — add bypass connections.")

        if score["conductivity"] < 0.5:
            recs.append("Low conductivity — improve liquidity between accounts.")

        total_income = sum(n.monthly_inflow for n in net.nodes.values())
        if total_income < net.monthly_expenses:
            recs.append("Monthly expenses exceed income — increase inflows or cut costs.")

        if not recs:
            recs.append("Your financial network looks resilient. Monitor articulation points over time.")

        return recs
