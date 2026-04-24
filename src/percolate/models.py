"""Data models for Percolate financial network."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class NodeType(Enum):
    CHECKING = "checking"
    SAVINGS = "savings"
    INVESTMENT = "investment"
    INCOME = "income"
    CREDIT = "credit"
    ASSET = "asset"
    EXPENSE = "expense"


@dataclass
class FinancialNode:
    id: str
    name: str
    node_type: NodeType
    value: float = 0.0
    monthly_inflow: float = 0.0
    monthly_outflow: float = 0.0
    capacity: float = 0.0
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def __post_init__(self):
        if not self.id:
            raise ValueError("Node id must not be empty")
        if self.capacity == 0.0:
            self.capacity = self.value


@dataclass
class FinancialEdge:
    source: str
    target: str
    liquidity: float = 1.0
    capacity: float = 0.0
    weight: float = 1.0

    def __post_init__(self):
        if not (0.0 <= self.liquidity <= 1.0):
            raise ValueError("Liquidity must be between 0 and 1")


@dataclass
class ShockScenario:
    name: str
    amount: float
    target_nodes: list[str] = field(default_factory=list)
    description: str = ""


@dataclass
class FinancialNetwork:
    nodes: dict[str, FinancialNode] = field(default_factory=dict)
    edges: list[FinancialEdge] = field(default_factory=list)
    monthly_expenses: float = 0.0
    name: str = "My Financial Network"

    def add_node(self, node: FinancialNode) -> None:
        self.nodes[node.id] = node

    def remove_node(self, node_id: str) -> None:
        if node_id in self.nodes:
            del self.nodes[node_id]
        self.edges = [
            e for e in self.edges if e.source != node_id and e.target != node_id
        ]

    def add_edge(self, edge: FinancialEdge) -> None:
        self.edges.append(edge)

    def get_neighbors(self, node_id: str) -> list[str]:
        neighbors = []
        for e in self.edges:
            if e.source == node_id:
                neighbors.append(e.target)
            elif e.target == node_id:
                neighbors.append(e.source)
        return neighbors

    def get_edge(self, source: str, target: str) -> Optional[FinancialEdge]:
        for e in self.edges:
            if (e.source == source and e.target == target) or (
                e.source == target and e.target == source
            ):
                return e
        return None

    def copy(self) -> FinancialNetwork:
        return FinancialNetwork(
            nodes={k: FinancialNode(**{f: getattr(v, f) for f in ["id", "name", "node_type", "value", "monthly_inflow", "monthly_outflow", "capacity", "created_at"]})
            for k, v in self.nodes.items()
        },
            edges=[
                FinancialEdge(e.source, e.target, e.liquidity, e.capacity, e.weight)
                for e in self.edges
            ],
            monthly_expenses=self.monthly_expenses,
            name=self.name,
        )
