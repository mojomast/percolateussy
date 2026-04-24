"""Screen for running shock simulations."""

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input, Label, Select, Static

from percolate.models import FinancialNetwork, ShockScenario
from percolate.core import PercolationEngine


class SimulationScreen(Screen):
    """Run invasion-percolation shock scenarios."""

    BINDINGS = [
        ("escape", "app.pop_screen", "Back"),
    ]

    def __init__(self, network: FinancialNetwork, **kwargs):
        self.network = network
        super().__init__(**kwargs)

    def compose(self) -> ComposeResult:
        yield Header()
        yield Label("[bold]Shock Simulation[/bold]")
        yield Static(
            "Define a shock scenario and see how it propagates through your network."
        )

        with Vertical(id="sim_form"):
            yield Input(placeholder="Scenario name", id="sim_name")
            yield Input(placeholder="Shock amount ($)", id="sim_amount")
            yield Select(
                [
                    (n.name, n.id)
                    for n in sorted(self.network.nodes.values(), key=lambda x: x.name)
                ],
                prompt="Target node",
                id="sim_target",
            )
            yield Button("Run Simulation", id="btn_run", variant="warning")
            yield Static("", id="sim_feedback")

        yield Label("[bold]Preset Scenarios[/bold]")
        with Vertical(id="presets"):
            yield Button("Job Loss (-$3,000/mo income)", id="preset_job", variant="primary")
            yield Button("Medical Bill (-$5,000)", id="preset_medical", variant="primary")
            yield Button("Market Crash (-30% investments)", id="preset_market", variant="primary")
            yield Static("", id="preset_feedback")

        yield Button("Back to Dashboard", id="btn_back", variant="default")
        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn_run":
            self._run_custom()
        elif event.button.id == "preset_job":
            self._run_preset("job_loss")
        elif event.button.id == "preset_medical":
            self._run_preset("medical")
        elif event.button.id == "preset_market":
            self._run_preset("market")
        elif event.button.id == "btn_back":
            self.app.pop_screen()

    def _run_custom(self) -> None:
        try:
            name = self.query_one("#sim_name", Input).value.strip() or "Custom Shock"
            amount = float(self.query_one("#sim_amount", Input).value or 0)
            target_sel = self.query_one("#sim_target", Select)
            target = target_sel.value
            targets = [target] if target and target is not Select.BLANK else []
            scenario = ShockScenario(name=name, amount=amount, target_nodes=targets)
            result = PercolationEngine(self.network).simulate_shock(scenario)
            self._display_result(scenario, result)
        except Exception as exc:
            self.query_one("#sim_feedback", Static).update(f"[red]Error: {exc}[/]")

    def _run_preset(self, preset: str) -> None:
        if preset == "job_loss":
            income_nodes = [n for n in self.network.nodes.values() if n.monthly_inflow > 0]
            if not income_nodes:
                self.query_one("#preset_feedback", Static).update(
                    "[red]No income nodes defined.[/]"
                )
                return
            target = income_nodes[0].id
            scenario = ShockScenario(
                name="Job Loss",
                amount=3000,
                target_nodes=[target],
                description="Loss of primary income source",
            )
        elif preset == "medical":
            checking = [n for n in self.network.nodes.values() if "check" in n.node_type.value]
            target = checking[0].id if checking else (
                list(self.network.nodes.keys())[0] if self.network.nodes else ""
            )
            if not target:
                self.query_one("#preset_feedback", Static).update(
                    "[red]No nodes available.[/]"
                )
                return
            scenario = ShockScenario(
                name="Medical Bill",
                amount=5000,
                target_nodes=[target],
                description="Unexpected medical expense",
            )
        elif preset == "market":
            inv = [n for n in self.network.nodes.values() if n.node_type.value == "investment"]
            if not inv:
                self.query_one("#preset_feedback", Static).update(
                    "[red]No investment nodes defined.[/]"
                )
                return
            target = inv[0].id
            val = inv[0].value * 0.30
            scenario = ShockScenario(
                name="Market Crash",
                amount=val,
                target_nodes=[target],
                description="30% drop in investment value",
            )
        else:
            return

        result = PercolationEngine(self.network).simulate_shock(scenario)
        self._display_result(scenario, result)

    def _display_result(self, scenario: ShockScenario, result: dict) -> None:
        lines: list[str] = []
        lines.append(f"[bold]Scenario:[/] {scenario.name}")
        lines.append(f"Amount: ${scenario.amount:,.0f}")
        lines.append(f"Survived: {'[green]Yes[/]' if result['survived'] else '[red]No[/]'}")
        lines.append(f"Broken nodes: {len(result['broken_nodes'])}")
        for nid in result["broken_nodes"]:
            lines.append(f"  - {self.network.nodes.get(nid, type('obj', (), {'name': nid})()).name}")
        lines.append(f"Broken edges: {len(result['broken_edges'])}")
        lines.append(f"Nodes remaining: {result['post_shock_metrics']['nodes_remaining']}")
        lines.append(f"Total value remaining: ${result['post_shock_metrics']['total_value']:,.0f}")
        lines.append(f"Spanning cluster size: {result['post_shock_metrics']['spanning_cluster_size']}")
        text = "\n".join(lines)
        self.query_one("#sim_feedback", Static).update(text)
        self.query_one("#preset_feedback", Static).update("")
