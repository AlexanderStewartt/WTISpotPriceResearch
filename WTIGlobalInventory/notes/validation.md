# Verified validation results

Live official downloads, not synthetic observations: 9,899 latest weekly records; 15 archived report rows. Thirty initial source files passed byte-size and SHA-256 checks. A subsequent official 2021 stock table used for the threshold review is also retained and verified by rebuild.

Eight tests passed (`python -m unittest discover -s tests -v`): unit conversion and unknown release precision; gap/missing-value suppression; four-week draw sign; live history parsing and duplicate rejection; incorrect source-key rejection; corrupted checksum rejection; explicit archived release/measurement date separation; offline rebuild with requests.get blocked.

Automated live checks: required fields, source keys, title/units, numeric conversion, source-series-period-vintage uniqueness, nonnegative stocks, observation before retrieval, Friday observation convention, interval spacing, missing numeric values, raw checksums/sizes, exact archive page/header period match and Cushing below corresponding national commercial crude stocks. Download transport is a whole workbook, so pagination is not applicable. No API completeness test is claimed.

Zero hard validation errors, zero explicit source-missing numeric tokens, 49 review flags (48 unusual intervals and one large stock change). Missing numeric tokens and absent rows are distinct: 101 expected Friday rows are absent inside source coverage, comprising six each for national commercial crude, SPR and distillate, and 83 for Cushing. Gasoline has no gaps. No imputations or deletions. Cushing gaps are in the early 2004-2007 history; none are treated as ordinary weekly changes.

The only >20-million-barrel consecutive level change is commercial crude's +21.563 million barrels for 2021-02-26. It is corroborated against the official 2021-03-03 archived Table 4 CSV (current 484.605, previous 463.042, difference 21.563 million barrels). This validates a real source-reported stock build rather than a conversion mistake. The event is retained and flagged; no causal conclusion is needed for this module.

All 15 archive/latest comparisons are zero for this retrieval. The recovered publication dates are 2025-01-02, 2025-01-08, 2025-01-15; corresponding observation dates are 2024-12-27, 2025-01-03, 2025-01-10. PDFs independently confirm million-barrel units. No exact release times or timezones, and no comprehensive first-release vintage history, were recovered.

Both PNG charts were visually inspected: product/geography/frequency titles, million-barrel axes, major/minor grids and sign conventions are readable. Stock lines break at absent source observations; early Cushing points are retained. pypdf was installed only for one-time source PDF text checks, not as a runtime requirement. Its warnings about malformed object pointers in EIA files did not prevent extracting the stock-table headings/units.

Detailed machine-readable results live in data/processed/validation_summary.json, validation_flags.csv, missing_observations.csv and coverage.csv. Monthly display coverage is in notes/monthly_assessment.csv. Methodology flags are selective and should not be mistaken for a complete EIA survey history.
