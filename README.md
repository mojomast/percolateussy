# Percolate

**Percolation Theory for Personal Financial Resilience**

Percolate models your finances as a porous medium and tells you whether your financial network "percolates" — whether there is a continuous path that keeps you solvent when shocks hit.

## Overview

- **Percolation threshold (p_c)**: The minimum fraction of financial resources you need to maintain connectivity.
- **Spanning cluster**: The continuous path from income to expenses that keeps you solvent.
- **Bottleneck sites**: Single points of failure where one lost resource breaks your safety net.
- **Invasion percolation**: Simulation of how shocks (job loss, medical bills, market crashes) propagate through your network.
- **Conductivity**: How easily money flows through your system under stress.

## Install

```bash
cd ~/builds/percolate
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Usage

```bash
# Run the TUI
python -m percolate.app

# Or after pip install
percolate
```

## Architecture

- `src/percolate/models.py` — Data models: `FinancialNode`, `FinancialEdge`, `FinancialNetwork`, `ShockScenario`
- `src/percolate/core.py` — Percolation algorithms:
  - Spanning cluster detection (BFS)
  - Percolation threshold estimation (Monte Carlo)
  - Articulation point detection (Tarjan)
  - Shock propagation (invasion percolation)
  - Conductivity / effective resistance
  - Composite resilience score
- `src/percolate/app.py` — Textual TUI application
- `src/percolate/screens/` — TUI screens: Main, Input, Simulation, Results
- `src/percolate/widgets/` — Reusable widgets: `NetworkGrid`
- `tests/test_core.py` — Unit tests for algorithms
- `tests/test_app.py` — Integration tests with Textual Pilot

## Running Tests

```bash
pytest tests/ -q
```

## Example Workflow

1. Launch the TUI.
2. Go to **Add / Edit Network** and create nodes (checking, savings, income, investments).
3. Add connections between nodes with liquidity scores.
4. Set your **monthly expenses**.
5. Return to the dashboard to see your **resilience score** and **p_c**.
6. Run **Shock Simulations** to see how job loss or a medical bill affects your network.
7. Check **Detailed Results** for recommendations on improving resilience.
