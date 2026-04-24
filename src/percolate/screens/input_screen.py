"""Screen for adding and editing network nodes and edges."""

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Button, Footer, Header, Input, Label, Select, Static

from percolate.models import FinancialEdge, FinancialNetwork, FinancialNode, NodeType


class InputScreen(Screen):
    """Add nodes and edges to the financial network."""

    BINDINGS = [
        ("escape", "app.pop_screen", "Back"),
    ]

    def __init__(self, network: FinancialNetwork, **kwargs):
        self.network = network
        super().__init__(**kwargs)

    def compose(self) -> ComposeResult:
        yield Header()
        yield Label("[bold]Add Financial Node[/bold]")
        with Vertical(id="node_form"):
            yield Input(placeholder="Node ID (e.g. checking_1)", id="node_id")
            yield Input(placeholder="Name (e.g. Main Checking)", id="node_name")
            yield Select(
                [(t.value, t) for t in NodeType],
                prompt="Select node type",
                id="node_type",
            )
            yield Input(placeholder="Value ($)", id="node_value")
            yield Input(placeholder="Monthly inflow ($)", id="node_inflow")
            yield Input(placeholder="Monthly outflow ($)", id="node_outflow")
            yield Input(placeholder="Capacity ($)", id="node_capacity")
            yield Button("Add Node", id="btn_add_node", variant="primary")
            yield Static("", id="node_feedback")

        yield Label("[bold]Add Connection (Edge)[/bold]")
        with Vertical(id="edge_form"):
            yield Input(placeholder="From node ID", id="edge_from")
            yield Input(placeholder="To node ID", id="edge_to")
            yield Input(placeholder="Liquidity (0.0 - 1.0)", id="edge_liquidity")
            yield Input(placeholder="Capacity ($)", id="edge_capacity")
            yield Button("Add Edge", id="btn_add_edge", variant="primary")
            yield Static("", id="edge_feedback")

        yield Label("[bold]Network Settings[/bold]")
        with Vertical(id="settings_form"):
            yield Input(
                placeholder="Monthly expenses ($)",
                id="monthly_expenses",
                value=str(self.network.monthly_expenses),
            )
            yield Button("Update Expenses", id="btn_expenses", variant="primary")
            yield Static("", id="settings_feedback")

        yield Button("Back to Dashboard", id="btn_back", variant="default")
        yield Footer()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn_add_node":
            self._add_node()
        elif event.button.id == "btn_add_edge":
            self._add_edge()
        elif event.button.id == "btn_expenses":
            self._update_expenses()
        elif event.button.id == "btn_back":
            self.app.pop_screen()

    def _add_node(self) -> None:
        try:
            nid = self.query_one("#node_id", Input).value.strip()
            name = self.query_one("#node_name", Input).value.strip()
            type_sel = self.query_one("#node_type", Select)
            node_type = type_sel.value
            value = float(self.query_one("#node_value", Input).value or 0)
            inflow = float(self.query_one("#node_inflow", Input).value or 0)
            outflow = float(self.query_one("#node_outflow", Input).value or 0)
            capacity = float(self.query_one("#node_capacity", Input).value or 0)

            if not nid or not name:
                self.query_one("#node_feedback", Static).update("[red]ID and name are required.[/]")
                return
            if node_type is Select.BLANK:
                self.query_one("#node_feedback", Static).update("[red]Select a node type.[/]")
                return

            node = FinancialNode(
                id=nid,
                name=name,
                node_type=node_type,
                value=value,
                monthly_inflow=inflow,
                monthly_outflow=outflow,
                capacity=capacity if capacity else value,
            )
            self.network.add_node(node)
            self.query_one("#node_feedback", Static).update(
                f"[green]Added node {name}.[/]"
            )
            # Clear inputs
            for input_id in ["node_id", "node_name", "node_value", "node_inflow", "node_outflow", "node_capacity"]:
                self.query_one(f"#{input_id}", Input).value = ""
        except Exception as exc:
            self.query_one("#node_feedback", Static).update(f"[red]Error: {exc}[/]")

    def _add_edge(self) -> None:
        try:
            src = self.query_one("#edge_from", Input).value.strip()
            tgt = self.query_one("#edge_to", Input).value.strip()
            liq = float(self.query_one("#edge_liquidity", Input).value or 1.0)
            cap = float(self.query_one("#edge_capacity", Input).value or 0.0)

            if not src or not tgt:
                self.query_one("#edge_feedback", Static).update("[red]Both nodes required.[/]")
                return
            if src not in self.network.nodes or tgt not in self.network.nodes:
                missing = []
                if src not in self.network.nodes:
                    missing.append(src)
                if tgt not in self.network.nodes:
                    missing.append(tgt)
                self.query_one("#edge_feedback", Static).update(
                    f"[red]Unknown nodes: {', '.join(missing)}[/]"
                )
                return

            edge = FinancialEdge(source=src, target=tgt, liquidity=liq, capacity=cap)
            self.network.add_edge(edge)
            self.query_one("#edge_feedback", Static).update(
                f"[green]Added edge {src} ↔ {tgt}.[/]"
            )
            for input_id in ["edge_from", "edge_to", "edge_liquidity", "edge_capacity"]:
                self.query_one(f"#{input_id}", Input).value = ""
        except Exception as exc:
            self.query_one("#edge_feedback", Static).update(f"[red]Error: {exc}[/]")

    def _update_expenses(self) -> None:
        try:
            val = float(self.query_one("#monthly_expenses", Input).value or 0)
            self.network.monthly_expenses = val
            self.query_one("#settings_feedback", Static).update(
                f"[green]Monthly expenses set to ${val:,.0f}.[/]"
            )
        except Exception as exc:
            self.query_one("#settings_feedback", Static).update(f"[red]Error: {exc}[/]")
