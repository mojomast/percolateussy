"""Main dashboard screen."""

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Label, Static

from percolate.models import FinancialNetwork
from percolate.widgets.network_grid import NetworkGrid
from percolate.core import PercolationEngine


class MainScreen(Screen):
    """Primary dashboard showing network overview and resilience score."""

    BINDINGS = [
        ("a", "add_node", "Add Node"),
        ("s", "simulate", "Simulate"),
        ("r", "results", "Results"),
        ("q", "quit", "Quit"),
    ]

    def __init__(self, network: FinancialNetwork, **kwargs):
        self.network = network
        super().__init__(**kwargs)

    def compose(self) -> ComposeResult:
        yield Header()
        yield Label("[bold]Percolate — Financial Resilience Dashboard[/bold]", id="title")

        with Horizontal():
            with Vertical(id="left_panel"):
                yield NetworkGrid(self.network, id="network_grid")
                yield Button("Add / Edit Network", id="btn_input", variant="primary")
                yield Button("Run Shock Simulation", id="btn_sim", variant="warning")
                yield Button("View Detailed Results", id="btn_results", variant="success")

            with Vertical(id="right_panel"):
                yield Static("[bold]Resilience Score[/bold]", id="score_header")
                yield Static("", id="score_panel")
                yield Static("[bold]Quick Stats[/bold]", id="stats_header")
                yield Static("", id="stats_panel")

        yield Footer()

    def on_mount(self) -> None:
        self._refresh_scores()

    def _refresh_scores(self) -> None:
        engine = PercolationEngine(self.network)
        score = engine.resilience_score()
        grid = self.query_one("#network_grid", NetworkGrid)
        grid.update_network(self.network)

        score_text = (
            f"Overall: [bold]{'%.1f' % score['overall']}[/bold] / 100\n"
            f"Percolation threshold (p_c): {score['pc']}\n"
            f"Conductivity: {score['conductivity']}\n"
            f"Spanning cluster: {'Yes' if score['has_spanning_cluster'] else 'No'}\n"
            f"Bottleneck sites: {len(score['articulation_points'])}"
        )
        self.query_one("#score_panel", Static).update(score_text)

        total_val = sum(n.value for n in self.network.nodes.values())
        total_in = sum(n.monthly_inflow for n in self.network.nodes.values())
        total_out = sum(n.monthly_outflow for n in self.network.nodes.values())
        stats_text = (
            f"Nodes: {len(self.network.nodes)}\n"
            f"Edges: {len(self.network.edges)}\n"
            f"Total value: ${total_val:,.0f}\n"
            f"Monthly inflow: ${total_in:,.0f}\n"
            f"Monthly outflow: ${total_out:,.0f}\n"
            f"Expenses: ${self.network.monthly_expenses:,.0f}"
        )
        self.query_one("#stats_panel", Static).update(stats_text)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn_input":
            self.app.push_screen("input_screen")
        elif event.button.id == "btn_sim":
            self.app.push_screen("simulation_screen")
        elif event.button.id == "btn_results":
            self.app.push_screen("results_screen")

    def action_add_node(self) -> None:
        self.app.push_screen("input_screen")

    def action_simulate(self) -> None:
        self.app.push_screen("simulation_screen")

    def action_results(self) -> None:
        self.app.push_screen("results_screen")
