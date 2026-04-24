"""Detailed results and recommendations screen."""

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Label, Static

from percolate.models import FinancialNetwork
from percolate.core import PercolationEngine


class ResultsScreen(Screen):
    """Show detailed percolation metrics and prescriptions."""

    BINDINGS = [
        ("escape", "app.pop_screen", "Back"),
    ]

    def __init__(self, network: FinancialNetwork, **kwargs):
        self.network = network
        super().__init__(**kwargs)

    def compose(self) -> ComposeResult:
        yield Header()
        yield Label("[bold]Detailed Percolation Analysis[/bold]")
        with Vertical(id="results_panel"):
            yield Static("", id="metrics")
            yield Static("", id="recommendations")
        yield Button("Back to Dashboard", id="btn_back", variant="default")
        yield Footer()

    def on_mount(self) -> None:
        self._refresh()

    def _refresh(self) -> None:
        engine = PercolationEngine(self.network)
        score = engine.resilience_score()
        recs = engine.recommendations()

        metrics_lines: list[str] = []
        metrics_lines.append("[bold]Resilience Score Breakdown[/bold]")
        metrics_lines.append("")
        metrics_lines.append(f"Overall score: {score['overall']} / 100")
        metrics_lines.append(f"Percolation threshold (p_c): {score['pc']}")
        metrics_lines.append(f"  → Score contribution: {score['pc_score']}")
        metrics_lines.append(f"Conductivity: {score['conductivity']}")
        metrics_lines.append(f"  → Score contribution: {score['conductivity_score']}")
        metrics_lines.append(f"Articulation penalty: -{score['articulation_penalty']}")
        metrics_lines.append(f"Spanning cluster bonus: +{score['spanning_bonus']}")
        metrics_lines.append(f"Coverage bonus: +{score['coverage_bonus']:.1f}")
        metrics_lines.append("")
        metrics_lines.append(f"Spanning cluster present: {'Yes' if score['has_spanning_cluster'] else 'No'}")
        metrics_lines.append(f"Bottleneck sites: {len(score['articulation_points'])}")
        for ap in score["articulation_points"]:
            name = self.network.nodes[ap].name if ap in self.network.nodes else ap
            metrics_lines.append(f"  - {name}")

        self.query_one("#metrics", Static).update("\n".join(metrics_lines))

        rec_lines: list[str] = []
        rec_lines.append("[bold]Recommendations[/bold]")
        rec_lines.append("")
        for r in recs:
            rec_lines.append(f"• {r}")
        self.query_one("#recommendations", Static).update("\n".join(rec_lines))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn_back":
            self.app.pop_screen()
