"""Integration tests for Percolate TUI using Textual Pilot."""

import pytest

from percolate.app import PercolateApp
from percolate.models import FinancialNetwork, FinancialNode, NodeType
from percolate.screens.main_screen import MainScreen
from percolate.screens.input_screen import InputScreen
from percolate.screens.simulation_screen import SimulationScreen
from percolate.screens.results_screen import ResultsScreen


@pytest.mark.asyncio
async def test_app_instantiates():
    app = PercolateApp()
    assert app is not None


@pytest.mark.asyncio
async def test_app_mounts_main_screen():
    app = PercolateApp()
    async with app.run_test(size=(120, 50)) as pilot:
        await pilot.pause()
        assert isinstance(app.screen, MainScreen)


@pytest.mark.asyncio
async def test_navigate_to_input_screen():
    app = PercolateApp()
    async with app.run_test(size=(120, 50)) as pilot:
        await pilot.pause()
        await pilot.click("#btn_input")
        await pilot.pause()
        assert isinstance(app.screen, InputScreen)


@pytest.mark.asyncio
async def test_navigate_to_simulation_screen():
    app = PercolateApp()
    async with app.run_test(size=(120, 50)) as pilot:
        await pilot.pause()
        await pilot.click("#btn_sim")
        await pilot.pause()
        assert isinstance(app.screen, SimulationScreen)


@pytest.mark.asyncio
async def test_navigate_to_results_screen():
    app = PercolateApp()
    async with app.run_test(size=(120, 50)) as pilot:
        await pilot.pause()
        await pilot.click("#btn_results")
        await pilot.pause()
        assert isinstance(app.screen, ResultsScreen)


@pytest.mark.asyncio
async def test_add_node_via_input_screen():
    app = PercolateApp()
    async with app.run_test(size=(120, 50)) as pilot:
        await pilot.pause()
        await pilot.click("#btn_input")
        await pilot.pause()

        await pilot.click("#node_id")
        await pilot.press("t", "e", "s", "t", "1")
        await pilot.click("#node_name")
        await pilot.press("T", "e", "s", "t", " ", "N", "o", "d", "e")
        await pilot.click("#node_type")
        await pilot.press("down")
        await pilot.press("enter")
        await pilot.click("#node_value")
        await pilot.press("1", "0", "0", "0")

        await pilot.click("#btn_add_node")
        await pilot.pause()

        assert "test1" in app.network.nodes
        assert app.network.nodes["test1"].name == "Test Node"


@pytest.mark.asyncio
async def test_add_edge_via_input_screen():
    net = FinancialNetwork()
    net.add_node(FinancialNode(id="a", name="A", node_type=NodeType.SAVINGS, value=100))
    net.add_node(FinancialNode(id="b", name="B", node_type=NodeType.SAVINGS, value=100))
    app = PercolateApp(network=net)
    async with app.run_test(size=(120, 80)) as pilot:
        await pilot.pause()
        await pilot.click("#btn_input")
        await pilot.pause()

        # Directly set widget values to avoid focus issues
        app.screen.query_one("#edge_from").value = "a"
        app.screen.query_one("#edge_to").value = "b"
        app.screen.query_one("#edge_liquidity").value = "0.8"

        await pilot.click("#btn_add_edge")
        await pilot.pause()

        assert len(app.network.edges) == 1
        assert app.network.edges[0].source == "a"
        assert app.network.edges[0].target == "b"


@pytest.mark.asyncio
async def test_back_button_returns_to_main():
    app = PercolateApp()
    async with app.run_test(size=(120, 50)) as pilot:
        await pilot.pause()
        await pilot.click("#btn_input")
        await pilot.pause()
        assert isinstance(app.screen, InputScreen)
        # Use Escape binding instead of clicking back button (may be off-screen)
        await pilot.press("escape")
        await pilot.pause()
        assert isinstance(app.screen, MainScreen)


@pytest.mark.asyncio
async def test_update_expenses():
    app = PercolateApp()
    async with app.run_test(size=(120, 80)) as pilot:
        await pilot.pause()
        await pilot.click("#btn_input")
        await pilot.pause()
        # Directly set the input value via widget attribute
        expenses_input = app.screen.query_one("#monthly_expenses")
        expenses_input.value = "3000"
        await pilot.click("#btn_expenses")
        await pilot.pause()
        assert app.network.monthly_expenses == 3000.0


@pytest.mark.asyncio
async def test_main_screen_shows_score_panel():
    app = PercolateApp()
    async with app.run_test(size=(120, 50)) as pilot:
        await pilot.pause()
        await pilot.pause()
        score = app.screen.query_one("#score_panel")
        assert score is not None


@pytest.mark.asyncio
async def test_results_screen_renders_metrics():
    net = FinancialNetwork(monthly_expenses=1000)
    net.add_node(FinancialNode(id="job", name="Job", node_type=NodeType.INCOME, value=0, monthly_inflow=2000))
    app = PercolateApp(network=net)
    async with app.run_test(size=(120, 50)) as pilot:
        await pilot.pause()
        await pilot.click("#btn_results")
        await pilot.pause()
        await pilot.pause()
        metrics = app.screen.query_one("#metrics")
        text = str(metrics.render())
        assert "Resilience Score Breakdown" in text


@pytest.mark.asyncio
async def test_simulation_screen_preset_buttons_exist():
    app = PercolateApp()
    async with app.run_test(size=(120, 50)) as pilot:
        await pilot.pause()
        await pilot.click("#btn_sim")
        await pilot.pause()
        await pilot.pause()
        assert app.screen.query_one("#preset_job") is not None
        assert app.screen.query_one("#preset_medical") is not None
        assert app.screen.query_one("#preset_market") is not None
