# WTI Spot Price Research

Research into how physical oil-market fundamentals and expectations relate to monthly Cushing WTI spot prices. This repository brings together five independently developed Python modules.

| Module | Scope |
| --- | --- |
| [WTIGlobalSupply](WTIGlobalSupply/README.md) | Country-level historical crude production, definitions, and coverage validation |
| [WTIGlobalInventory](WTIGlobalInventory/README.md) | U.S. EIA inventories and international JODI stock histories |
| [WTIRefineryOperations](WTIRefineryOperations/README.md) | Refinery inputs, utilization, capacity, and archived reports |
| [WTIGlobalDemand](WTIGlobalDemand/README.md) | Petroleum demand proxies and transport activity |
| [WTIModelResearch](WTIModelResearch/README.md) | Monthly integration, XGBoost/Ridge comparisons, feature experiments, and diagnostics |

## Research status

The completed experiments are **hindsight/oracle studies**: target-month realized fundamentals and revised histories are deliberately allowed. They are not deployable forecasts, causal estimates, or trading strategies. Reused validation and previously inspected test periods provide exploratory evidence.

Experiment A estimates monthly price levels without price-history predictors. Experiment B estimates monthly dollar changes using fundamentals and price history, then reconstructs price from the preceding month's actual price.

The feature-engineering experiment reduced A validation MAE from $12.727 to $10.408/barrel, but persistence remained better at $4.691. New physical transformations and external signals did not establish an improvement over the strongest B controls. Original-core B Ridge achieved $3.931 validation MAE, versus original-core B XGBoost at $4.251. The isolated U.S.-changes experiment also did not beat original B.

Read the detailed reports, including sample restrictions and limitations:

- [Original modeling experiment](WTIModelResearch/notes/experiment_report.md)
- [Model diagnostics](WTIModelResearch/notes/model_diagnostics.md)
- [Feature-engineering experiment](WTIModelResearch/notes/feature_engineering_report.md)
- [Compact U.S. changes experiment](WTIModelResearch/experiments/us_changes_small/report.md)

## Running the modules

Each module has its own dependencies and commands. Run commands from inside the relevant module directory and follow its README. Keep modules as siblings, as shown here. Some older instructions and saved provenance refer to the author's former Windows paths; adjust workspace locations rather than interpreting these as portable commands.

## What this initial publication includes

Source code, configurations, tests, methodology notes, selected result tables, and charts. Original working folders are preserved separately.

Raw downloads, source snapshots, processed source datasets, virtual environments, credentials, logs, and saved model binaries are excluded. Therefore a fresh clone does **not** contain the caches required for offline reproduction. Consult each module's collection instructions to obtain data; some experiment pipelines intentionally require immutable historical snapshots and may not reproduce the published vintage from current downloads. Tables and reports document the historical run, not a guarantee that today's source data are identical.

Source data remain subject to their publishers' terms. No license for source data or project code is implied by this publication.

## Planned research

A separate document-processing module is being designed to reconstruct historically available oil-market expectations from official announcements and geopolitical reporting. That pipeline has not yet been implemented here.
