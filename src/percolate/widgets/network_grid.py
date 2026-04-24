"""Network grid visualization widget."""

from textual.widgets import Static

from percolate.models import FinancialNetwork
from percolate.core import PercolationEngine


class NetworkGrid(Static):
    """Render a compact ASCII representation of the financial network."""

    def __init__(self, network: FinancialNetwork, **kwargs):
        self.network = network
        super().__init__(**kwargs)

    def update_network(self, network: FinancialNetwork) -> None:
        self.network = network
        self.refresh()

    def render(self) -> str:
        if not self.network.nodes:
            return "[dim]No network nodes yet. Use 'Add Node' to build your financial network.[/]"

        engine = PercolationEngine(self.network)
        span = engine.spanning_cluster_nodes()
        aps = set(engine.articulation_points())

        lines: list[str] = []
        lines.append("[bold]Financial Network Topology[/bold]")
        lines.append("")

        # Build adjacency for display
        adj: dict[str, list[str]] = {nid: [] for nid in self.network.nodes}
        for e in self.network.edges:
            if e.source in adj and e.target in adj:
                adj[e.source].append(e.target)
                adj[e.target].append(e.source)

        for nid, node in sorted(self.network.nodes.items(), key=lambda x: x[1].name):
            in_cluster = "[green]●[/]" if nid in span else "[red]○[/]"
            is_ap = " [yellow]⚠[/]" if nid in aps else "  "
            val = f"${node.value:,.0f}" if node.value else ""
            inflow = f"+${node.monthly_inflow:,.0f}/mo" if node.monthly_inflow else ""
            outflow = f"-${node.monthly_outflow:,.0f}/mo" if node.monthly_outflow else ""
            neighbors = ", ".join(
                self.network.nodes[n].name for n in adj[nid] if n in self.network.nodes
            )
            conn = f" → {neighbors}" if neighbors else ""
            lines.append(
                f"{in_cluster}{is_ap} [bold]{node.name}[/] ({node.node_type.value}) "
                f"{val} {inflow} {outflow}{conn}"
            )

        lines.append("")
        lines.append(
            f"[dim]Legend: [green]●[/] in spanning cluster  [red]○[/] isolated  "
            f"[yellow]⚠[/] bottleneck site[/dim]"
        )
        return "\n".join(lines)
