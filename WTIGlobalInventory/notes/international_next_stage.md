# Next source: official JODI-Oil monthly closing stocks

**Continuation status:** JODI implementation is now authorized and underway. This file preserves the original pre-collection assessment; its unmeasured-coverage statements refer to that earlier stage. Current definitions and measured results are in [JODI source assessment](jodi_source_inventory.md), [output contract](jodi_data_dictionary.md), and data/processed/international/coverage.csv.

[Overview](https://www.jodidata.org/oil/database/overview.aspx), [downloads](https://www.jodidata.org/oil/database/data-downloads.aspx), [manual](https://www.jodidata.org/_resources/files/downloads/manuals/jodi-oil-2nd-manual.pdf), [FAQ](https://www.jodidata.org/oil/support/faqs.aspx).

The published database scope begins January 2002, covers over 90 reporting economies and is updated monthly. Closing stocks are end-month primary inventories within national territory, with government stocks potentially included; this is not automatically equivalent to EIA commercial crude excluding SPR. Products include crude, gasoline and gas/diesel oil, with product and total/component distinctions that must remain explicit.

Candidate first comparison panel: Canada (CA), Japan (JP), South Korea (KR), Germany (DE), United Kingdom (GB), France (FR), with United States (US) as a reconciliation anchor. These are candidates, not a verified inventory panel. Country-specific first/last stock observations, missingness counts, strategic-stock inclusions and latest reporting lag remain **unmeasured** because international collection is outside this task. Use the official monthly country availability workbook and country notes before deciding eligibility; economy participation alone does not establish stock coverage.

Public annual CSV downloads need no paid access. The newer REST API requires a JODI website account, which was not created. Choose official CSV files for a future implementation. Preserve quality/availability codes and missing values; JODI does not fill gaps in submissions. Select stock-level units (e.g. thousand barrels), not flow-rate units, and inspect national density conversions when mass units appear. Public revised histories also do not supply a complete historical release/vintage record.

Next-stage gate: assess stock-level coverage and definitions for each candidate, then collect a clearly labeled partial country panel with dated snapshots. Never label it complete global inventories. No international collection was implemented here.
