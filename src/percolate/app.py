"""Percolate TUI application."""

from textual.app import App

from percolate.models import FinancialNetwork
from percolate.screens.main_screen import MainScreen
from percolate.screens.input_screen import InputScreen
from percolate.screens.simulation_screen import SimulationScreen
from percolate.screens.results_screen import ResultsScreen


class PercolateApp(App):
    """Main Textual application for Percolate."""

    CSS = """
    Screen { align: center middle; }
    #title { text-align: center; margin: 1; }
    #left_panel { width: 60%; padding: 1; }
    #right_panel { width: 40%; padding: 1; }
    #score_header, #stats_header { margin-top: 1; text-style: bold; }
    #score_panel, #stats_panel { padding: 1; border: solid green; }
    #network_grid { height: auto; margin: 1; padding: 1; border: solid blue; }
    Button { margin: 1; }
    #node_form, #edge_form, #settings_form, #sim_form, #presets {
        padding: 1;
        border: solid gray;
        height: auto;
    }
    #results_panel { padding: 1; border: solid gray; height: auto; }
    """

    def __init__(self, network: FinancialNetwork | None = None, **kwargs):
        self.network = network or FinancialNetwork()
        super().__init__(**kwargs)

    def on_mount(self) -> None:
        self.push_screen(MainScreen(self.network, name="main_screen"))

    def push_screen(self, screen) -> None:
        if isinstance(screen, str):
            if screen == "input_screen":
                super().push_screen(InputScreen(self.network, name=screen))
            elif screen == "simulation_screen":
                super().push_screen(SimulationScreen(self.network, name=screen))
            elif screen == "results_screen":
                super().push_screen(ResultsScreen(self.network, name=screen))
            elif screen == "main_screen":
                super().push_screen(MainScreen(self.network, name=screen))
            else:
                super().push_screen(screen)
        else:
            super().push_screen(screen)


def main():
    app = PercolateApp()
    app.run()


if __name__ == "__main__":
    main()
