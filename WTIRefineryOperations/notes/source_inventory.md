# Source inventory

Exact IDs and URLs were discovered from official EIA tables before full collection. See `config/sources.yaml` and `data/processed/coverage.csv` for verified series-level coverage.

|Geography|Frequency|Measurement|Series ID|Official download|
|---|---|---|---|---|
|US|weekly|crude_inputs|PET.WCRRIUS2.W|https://www.eia.gov/dnav/pet/hist_xls/WCRRIUS2w.xls|
|US|weekly|gross_inputs|PET.WGIRIUS2.W|https://www.eia.gov/dnav/pet/hist_xls/WGIRIUS2w.xls|
|US|weekly|operable_capacity|PET.WOCLEUS2.W|https://www.eia.gov/dnav/pet/hist_xls/WOCLEUS2w.xls|
|US|weekly|utilization|PET.WPULEUS3.W|https://www.eia.gov/dnav/pet/hist_xls/WPULEUS3w.xls|
|US|monthly|gross_inputs|PET.MGIRIUS2.M|https://www.eia.gov/dnav/pet/hist_xls/MGIRIUS2m.xls|
|US|monthly|operable_capacity|PET.MOCLEUS2.M|https://www.eia.gov/dnav/pet/hist_xls/MOCLEUS2m.xls|
|US|monthly|utilization|PET.MOPUEUS2.M|https://www.eia.gov/dnav/pet/hist_xls/MOPUEUS2m.xls|
|US|monthly|crude_inputs|PET.MCRRO_NUS_1.M|https://www.eia.gov/dnav/pet/hist_xls/MCRRO_NUS_1m.xls|
|US|monthly|crude_inputs_refiner_blender|PET.MCRRIUS2.M|https://www.eia.gov/dnav/pet/hist_xls/MCRRIUS2m.xls|
|US|annual|operable_capacity|PET.8_NA_8D0_NUS_4.A|https://www.eia.gov/dnav/pet/hist_xls/8_NA_8D0_NUS_4a.xls|
|US|annual|operable_capacity_stream|PET.8_NA_8D0_NUS_5.A|https://www.eia.gov/dnav/pet/hist_xls/8_NA_8D0_NUS_5a.xls|
|PADD1|weekly|crude_inputs|PET.WCRRIP12.W|https://www.eia.gov/dnav/pet/hist_xls/WCRRIP12w.xls|
|PADD1|weekly|gross_inputs|PET.WGIRIP12.W|https://www.eia.gov/dnav/pet/hist_xls/WGIRIP12w.xls|
|PADD1|weekly|operable_capacity|PET.W_NA_YRL_R10_MBBLD.W|https://www.eia.gov/dnav/pet/hist_xls/W_NA_YRL_R10_MBBLDw.xls|
|PADD1|weekly|utilization|PET.W_NA_YUP_R10_PER.W|https://www.eia.gov/dnav/pet/hist_xls/W_NA_YUP_R10_PERw.xls|
|PADD1|monthly|gross_inputs|PET.MGIRIP12.M|https://www.eia.gov/dnav/pet/hist_xls/MGIRIP12m.xls|
|PADD1|monthly|operable_capacity|PET.MOCLEP12.M|https://www.eia.gov/dnav/pet/hist_xls/MOCLEP12m.xls|
|PADD1|monthly|utilization|PET.MOPUEP12.M|https://www.eia.gov/dnav/pet/hist_xls/MOPUEP12m.xls|
|PADD1|monthly|crude_inputs|PET.MCRRO_R10_1.M|https://www.eia.gov/dnav/pet/hist_xls/MCRRO_R10_1m.xls|
|PADD1|monthly|crude_inputs_refiner_blender|PET.MCRRIP12.M|https://www.eia.gov/dnav/pet/hist_xls/MCRRIP12m.xls|
|PADD1|annual|operable_capacity|PET.8_NA_8D0_R10_4.A|https://www.eia.gov/dnav/pet/hist_xls/8_NA_8D0_R10_4a.xls|
|PADD1|annual|operable_capacity_stream|PET.8_NA_8D0_R10_5.A|https://www.eia.gov/dnav/pet/hist_xls/8_NA_8D0_R10_5a.xls|
|PADD2|weekly|crude_inputs|PET.WCRRIP22.W|https://www.eia.gov/dnav/pet/hist_xls/WCRRIP22w.xls|
|PADD2|weekly|gross_inputs|PET.WGIRIP22.W|https://www.eia.gov/dnav/pet/hist_xls/WGIRIP22w.xls|
|PADD2|weekly|operable_capacity|PET.W_NA_YRL_R20_MBBLD.W|https://www.eia.gov/dnav/pet/hist_xls/W_NA_YRL_R20_MBBLDw.xls|
|PADD2|weekly|utilization|PET.W_NA_YUP_R20_PER.W|https://www.eia.gov/dnav/pet/hist_xls/W_NA_YUP_R20_PERw.xls|
|PADD2|monthly|gross_inputs|PET.MGIRIP22.M|https://www.eia.gov/dnav/pet/hist_xls/MGIRIP22m.xls|
|PADD2|monthly|operable_capacity|PET.MOCLEP22.M|https://www.eia.gov/dnav/pet/hist_xls/MOCLEP22m.xls|
|PADD2|monthly|utilization|PET.MOPUEP22.M|https://www.eia.gov/dnav/pet/hist_xls/MOPUEP22m.xls|
|PADD2|monthly|crude_inputs|PET.MCRRO_R20_1.M|https://www.eia.gov/dnav/pet/hist_xls/MCRRO_R20_1m.xls|
|PADD2|monthly|crude_inputs_refiner_blender|PET.MCRRIP22.M|https://www.eia.gov/dnav/pet/hist_xls/MCRRIP22m.xls|
|PADD2|annual|operable_capacity|PET.8_NA_8D0_R20_4.A|https://www.eia.gov/dnav/pet/hist_xls/8_NA_8D0_R20_4a.xls|
|PADD2|annual|operable_capacity_stream|PET.8_NA_8D0_R20_5.A|https://www.eia.gov/dnav/pet/hist_xls/8_NA_8D0_R20_5a.xls|
|PADD3|weekly|crude_inputs|PET.WCRRIP32.W|https://www.eia.gov/dnav/pet/hist_xls/WCRRIP32w.xls|
|PADD3|weekly|gross_inputs|PET.WGIRIP32.W|https://www.eia.gov/dnav/pet/hist_xls/WGIRIP32w.xls|
|PADD3|weekly|operable_capacity|PET.W_NA_YRL_R30_MBBLD.W|https://www.eia.gov/dnav/pet/hist_xls/W_NA_YRL_R30_MBBLDw.xls|
|PADD3|weekly|utilization|PET.W_NA_YUP_R30_PER.W|https://www.eia.gov/dnav/pet/hist_xls/W_NA_YUP_R30_PERw.xls|
|PADD3|monthly|gross_inputs|PET.MGIRIP32.M|https://www.eia.gov/dnav/pet/hist_xls/MGIRIP32m.xls|
|PADD3|monthly|operable_capacity|PET.MOCLEP32.M|https://www.eia.gov/dnav/pet/hist_xls/MOCLEP32m.xls|
|PADD3|monthly|utilization|PET.MOPUEP32.M|https://www.eia.gov/dnav/pet/hist_xls/MOPUEP32m.xls|
|PADD3|monthly|crude_inputs|PET.MCRRO_R30_1.M|https://www.eia.gov/dnav/pet/hist_xls/MCRRO_R30_1m.xls|
|PADD3|monthly|crude_inputs_refiner_blender|PET.MCRRIP32.M|https://www.eia.gov/dnav/pet/hist_xls/MCRRIP32m.xls|
|PADD3|annual|operable_capacity|PET.8_NA_8D0_R30_4.A|https://www.eia.gov/dnav/pet/hist_xls/8_NA_8D0_R30_4a.xls|
|PADD3|annual|operable_capacity_stream|PET.8_NA_8D0_R30_5.A|https://www.eia.gov/dnav/pet/hist_xls/8_NA_8D0_R30_5a.xls|
|PADD4|weekly|crude_inputs|PET.WCRRIP42.W|https://www.eia.gov/dnav/pet/hist_xls/WCRRIP42w.xls|
|PADD4|weekly|gross_inputs|PET.WGIRIP42.W|https://www.eia.gov/dnav/pet/hist_xls/WGIRIP42w.xls|
|PADD4|weekly|operable_capacity|PET.W_NA_YRL_R40_MBBLD.W|https://www.eia.gov/dnav/pet/hist_xls/W_NA_YRL_R40_MBBLDw.xls|
|PADD4|weekly|utilization|PET.W_NA_YUP_R40_PER.W|https://www.eia.gov/dnav/pet/hist_xls/W_NA_YUP_R40_PERw.xls|
|PADD4|monthly|gross_inputs|PET.MGIRIP42.M|https://www.eia.gov/dnav/pet/hist_xls/MGIRIP42m.xls|
|PADD4|monthly|operable_capacity|PET.MOCLEP42.M|https://www.eia.gov/dnav/pet/hist_xls/MOCLEP42m.xls|
|PADD4|monthly|utilization|PET.MOPUEP42.M|https://www.eia.gov/dnav/pet/hist_xls/MOPUEP42m.xls|
|PADD4|monthly|crude_inputs|PET.MCRRO_R40_1.M|https://www.eia.gov/dnav/pet/hist_xls/MCRRO_R40_1m.xls|
|PADD4|monthly|crude_inputs_refiner_blender|PET.MCRRIP42.M|https://www.eia.gov/dnav/pet/hist_xls/MCRRIP42m.xls|
|PADD4|annual|operable_capacity|PET.8_NA_8D0_R40_4.A|https://www.eia.gov/dnav/pet/hist_xls/8_NA_8D0_R40_4a.xls|
|PADD4|annual|operable_capacity_stream|PET.8_NA_8D0_R40_5.A|https://www.eia.gov/dnav/pet/hist_xls/8_NA_8D0_R40_5a.xls|
|PADD5|weekly|crude_inputs|PET.WCRRIP52.W|https://www.eia.gov/dnav/pet/hist_xls/WCRRIP52w.xls|
|PADD5|weekly|gross_inputs|PET.WGIRIP52.W|https://www.eia.gov/dnav/pet/hist_xls/WGIRIP52w.xls|
|PADD5|weekly|operable_capacity|PET.W_NA_YRL_R50_MBBLD.W|https://www.eia.gov/dnav/pet/hist_xls/W_NA_YRL_R50_MBBLDw.xls|
|PADD5|weekly|utilization|PET.W_NA_YUP_R50_PER.W|https://www.eia.gov/dnav/pet/hist_xls/W_NA_YUP_R50_PERw.xls|
|PADD5|monthly|gross_inputs|PET.MGIRIP52.M|https://www.eia.gov/dnav/pet/hist_xls/MGIRIP52m.xls|
|PADD5|monthly|operable_capacity|PET.MOCLEP52.M|https://www.eia.gov/dnav/pet/hist_xls/MOCLEP52m.xls|
|PADD5|monthly|utilization|PET.MOPUEP52.M|https://www.eia.gov/dnav/pet/hist_xls/MOPUEP52m.xls|
|PADD5|monthly|crude_inputs|PET.MCRRO_R50_1.M|https://www.eia.gov/dnav/pet/hist_xls/MCRRO_R50_1m.xls|
|PADD5|monthly|crude_inputs_refiner_blender|PET.MCRRIP52.M|https://www.eia.gov/dnav/pet/hist_xls/MCRRIP52m.xls|
|PADD5|annual|operable_capacity|PET.8_NA_8D0_R50_4.A|https://www.eia.gov/dnav/pet/hist_xls/8_NA_8D0_R50_4a.xls|
|PADD5|annual|operable_capacity_stream|PET.8_NA_8D0_R50_5.A|https://www.eia.gov/dnav/pet/hist_xls/8_NA_8D0_R50_5a.xls|

## Definitions and access
Public DNAV XLS downloads require no credentials and contain full histories, not paginated responses. The documented optional API bridge is `https://api.eia.gov/v2/seriesid/{series_id}`; it requires local EIA_API_KEY. API data pages use offset/length and a 5,000-row limit; the implementation checks total and unique periods. No authenticated API request was verified in this run.

Weekly WPSR observations are weekly estimates labeled by week ending (normally Friday). Monthly PSM histories are survey-based reported/revised monthly observations; YYYY-MM is the month, not a release date. Annual capacity is as of January 1, not an annual average. Preserve earlier observations and source gaps. Current histories can be revised; retrieval snapshots do not recover original vintages.

Daily flow and weekly/monthly capacity downloads use thousand barrels/day, converted by /1000 to million barrels/day. Refiner-only monthly crude downloads are thousand barrels per month, divided by actual days in that month and 1000. Refinery-and-blender monthly crude daily rates are retained as a separate measurement. Annual capacity uses barrels/calendar day or barrels/stream day, converted by /1,000,000 and kept separate. Percent is unchanged. Operating and idle capacity columns are not collected as operable capacity substitutes. Planned capacity is excluded.

Crude input and gross distillation input are distinct. Gross includes other feedstocks; crude net input can include other processing units. Operable includes operating plus idle capacity available within 30 days, or repairable within 90 days. Calendar-day capacity allows normal downtime and constraints; stream-day is optimal continuous throughput. Monthly utilization uses gross inputs / operable calendar-day capacity. Weekly uses latest reported monthly operable capacity with unrounded inputs. Published percentages can therefore differ slightly from ratios using displayed rounded numbers. Rates above 100% are retained, not treated as physical outages or spare capacity.

National geography is 50 states and DC; the five PADDs partition that geography. Never add national and PADD totals, or sum percentages. Capacity report survey scope includes possessions, but these DNAV national/PADD series are the 50-state/DC aggregate; do not substitute broad individual-refinery workbook totals.

Sources inspected: [API documentation](https://www.eia.gov/opendata/documentation.php), [weekly definitions](https://www.eia.gov/dnav/pet/TblDefs/pet_pnp_wiup_tbldef2.asp), [monthly definitions](https://www.eia.gov/dnav/pet/TblDefs/pet_pnp_unc_tbldef2.asp), [WPSR notes](https://www.eia.gov/petroleum/supply/weekly/pdf/appendixb.pdf), [PSM notes](https://www.eia.gov/petroleum/supply/monthly/pdf/psmnotes.pdf), [capacity report and archives](https://www.eia.gov/petroleum/refinerycapacity/index.php).

## Releases, revisions and methodology
Do not assign routine release schedules to observations. Latest-history release dates stay null; report-level dates are saved only when verified in report text. WPSR estimates and monthly revisions are distinct. No exhaustive historical definition-change audit is claimed; all records carry methodology_review_status=not_exhaustively_reviewed. Source gaps, unusual ranges and material changes are recorded in validation outputs for review, never automatically corrected. See archive pilot and decisions for recovered vintage evidence. Annual reports publish months after January 1; availability is release date only when verified.

## International and later scope
[JODI Oil downloads](https://www.jodidata.org/oil/database/data-downloads.aspx) offer monthly country/product/flow observations from 2002 onward. Refinery intake needs checks against the JODI manual, country reporting completeness, crude versus total-feed definitions, unit conversions and status flags before integration. Official [overview](https://www.jodidata.org/oil/database/overview.aspx) verifies January 2002 onward; [FAQ](https://www.jodidata.org/about-jodi/faqs.aspx) describes roughly 80 reporting countries/economies. [Manual](https://www.jodidata.org/_resources/files/downloads/manuals/jodi-oil-2nd-manual.pdf) defines intake as actual throughputs rather than deliveries and documents country deviations for condensate, NGL and feedstocks. Coverage varies by country and reporting month; it is not a global census. International collection is not implemented. Later: product output, event-evidenced outages/maintenance and crack spreads. Recommended next step: expand archived WPSR/PSM release vintages.

## Follow-up verified sources

Official WPSR and PSM archive indexes: https://www.eia.gov/petroleum/supply/weekly/archive/ and https://www.eia.gov/petroleum/supply/monthly/archive/ . Exact successful report pages and table URLs, release evidence, retrieval dates and SHA256 are in data/processed/vintages/releases.csv and report_index.json. Only WPSR Table 2 refinery levels and the explicitly titled PSM refinery-input table are extracted. PSM table numbers and CSV paths change; the parser discovers the table by title. Unrecovered pages are listed in recovery_gaps.csv. See archive_expansion.md and vintage_interface.md.

JODI official primary annual CSV pilot (2002, 2025, 2026), REFINOBS products and codes are documented in jodi_assessment.md, with exact URLs/checksums in data/processed/jodi_pilot/collection_index.json. This supersedes the first-stage assessment-only/no-pilot status above, without expanding into a full international rollout. JODI pilot latest revised snapshots have unknown historical availability.

PADD4 fresh source-value and rounding review: targeted_utilization_review.md; output targeted_utilization_review.csv. Reported values are unchanged.
