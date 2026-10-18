# Global historical supply quality review — 2026-10-10

Reviewed the actual saved API pages, tables, comparison output, collector and cleaner in `C:\Users\admin\OneDrive\WTIGlobalSupply`. Scope is historical production validation only. The data support exploratory country-level research with the limitations below. They do not yet support an unqualified, independently closed global country aggregate or historical information-set backtests.

## Verified source and integrity

Official endpoint: `https://api.eia.gov/v2/international/data/`; monthly, product 57 **crude oil including lease condensate**, activity 1 production, unit TBPD. Canonical IDs are `INTL.57-1-{countryRegionId}-TBPD.M`. Native values divide by 1,000 to obtain million barrels/day. Total liquids, exports, forecasts and targets are not substituted. [EIA API documentation](https://www.eia.gov/opendata/documentation.php) and the saved metadata/source plan establish the selection.

The saved run contains 76,437 rows across 16 pages. Offline replay checks every payload SHA256, API total, page count/row counts, sorting, duplicates, monthly dates and selected units/product/activity. Original source bytes, original run manifest and four original national datasets were preserved; 105 baseline files pass exact hash comparison. New small official diagnostic responses are separately stored in `data/raw/eia_quality/`. Raw responses can echo credentials and must stay local and ignored. No raw request objects were printed.

## Geographic classification and historical boundaries

All 6,136 previously unresolved rows were investigated using the actual EIA `countryRegionTypeId`/`countryRegionTypeName`, native IDs/names and quality flags. The complete metadata inventory (including entities without rows) and mappings are in `quality_geography_audit.csv` and executable `config/eia_global.yaml`. Every exclusion has a documented reason. Zero unclassified source rows remain; this does **not** mean every territorial overlap is resolved.

| Previously unresolved native entities | Finding and canonical treatment |
|---|---|
| WP13, WP14, WP15, WP16, WP17, WP18, WP25, WP27 | EIA explicitly marks these as **Region**, despite country names. BRA, CAN, CHN, IND, JPN, MEX, RUS, USA respectively match them exactly in all 318 months. Retain aliases separately; add nothing from them. |
| PERG, WP11 | Official Region: Persian Gulf and Australia/New Zealand aggregates. Retain as group totals, never add to country members. |
| SCG | EIA Country: former Serbia and Montenegro statistical predecessor. Add 60 supplied numeric months during Jan 2000–Dec 2005 under stable `EIA:SCG`, with 2003 absent. SRB/MNE have no numeric observations before Jan 2006. No overlapping predecessor/successor quantities. |
| CSK, DDR, DEUW, SUN, YUG | Former Czechoslovakia, East/West Germany, USSR and Yugoslavia. All selected rows null and carry EIA flag 3: entity does not exist in the statistical period. Outside the target-window statistical geography; no invented predecessor splice. Exact pre-2000 legal end dates are not needed for inclusion and are not guessed. |
| HITZ | Hawaiian Trade Zone, a historical statistical trade area, not an additional sovereign producer. All target rows null/flag 3; exact original validity interval not established. Exclude explicitly. |
| DEUO, GBRO, NLDO | Offshore “used for load only” placeholders for Germany, UK and Netherlands. Twelve null rows each in 2020 carry flag 11, initialized row. No additional offshore quantity. |
| NLDA | Former Netherlands Antilles: 270 zero rows, Jan 2004–Jun 2026, including dates after dissolution. Historical territory overlap with constituent/successor ISO territories is ambiguous; retain separately, do not force into the country panel. |
| USIQ, WAK | Legacy U.S. Pacific Islands and Wake Island: 270 zero rows each, Jan 2004–Jun 2026. Potential overlap with ISO islands/UMI unresolved. Exclude explicitly rather than infer a geographic partition from equal zeros. |
| USOH | U.S. Territories metadata entity, no responsive selected source rows. Exclude potentially overlapping umbrella geography. |
| XKS | Kosovo EIA country code; only 96 null/flag-3 months, Jan 2000–Dec 2007. No valid selected production observations; do not infer post-2008 zeros or settle sovereignty through this dataset. |

Current ISO extraction geographies remain 215, including 27 territories/special areas and 188 other ISO geographies; names/IDs are statistical extraction identifiers, not assertions about sovereignty. One historical predecessor adds a 216th panel entity. Of these, 101 current ISO geographies and the historical predecessor have positive observations. Micronesia (FSM), Northern Mariana Islands (MNP) and Tuvalu (TUV) have metadata but no matching monthly series; they remain coverage entries without invented monthly values.

EIA **statistical** applicability differs from legal independence. Reviewed statistical starts are Jan 2006 for SRB/MNE, Jan 2012 for SSD and Jan 2003 for TLS, based on explicit flag-3 rows. SCG statistics end Dec 2005. The [UN succession history](https://www.un.org/en/about-us/member-states/yugoslavia) documents the June 2006 dissolution and the earlier name change; the EIA predecessor is a retrospective statistical geography across both names. South Sudan's legal boundary is July 2011 and [Timor-Leste's May 2002 independence](https://press.un.org/en/2002/sc7403.doc.htm) is separately documented. Thus some flag-3 periods occur after legal independence, while successors can have EIA observations before sovereign separation. `quality_missing_observations.csv` distinguishes these boundary mismatches; `outside_entity_lifetime` means **EIA statistical entity applicability**, not necessarily legal nonexistence. [UN historical state notes](https://cdn.un.org/unyearbook/yun/chapter_pdf/2013YUN/2013_CH1.pdf) and [Netherlands official treaty notice](https://verdragenbank.overheid.nl/en/Treaty/Details/009168_p.html) provide legal context; Netherlands Antilles ceased to exist on 10 October 2010. No production is reassigned merely because a legal date differs from a source statistical boundary.

## World reconciliation

Residual convention: collected-country sum minus matching published EIA world; material threshold 0.02 million barrels/day. `quality_world_material_months.csv` ranks **all 96 material months**, January 2000–December 2007. All months from January 2008 onward reconcile to floating-point precision, although this arithmetic identity does not establish zero production for omitted/missing geographies.

| Diagnostic | Before | After |
|---|---:|---:|
| Largest absolute residual, Aug 2007 | 0.910354 mb/d | 0.910354 mb/d |
| Months above 0.02 mb/d | 96 | 96 |
| Valid predecessor observations included | 0 | 60 |

At the largest residual, country sum is 74.403528 mb/d versus EIA world 73.493174. EIA's seven primary regional totals themselves add to world within floating-point precision in all 318 months. Reviewed positive-producer geographic assignments in `config/quality_regions.yaml` allow diagnostic regional decomposition; they are transparent analyst assignments, not a claim that a downloaded official membership table exists. All positive source geographies are assigned, and numeric closure is checked. Unknown missing values remain unknown.

At Aug 2007, North America (USA/CAN/MEX) country sum exceeds its published EIA regional total by **0.910354 mb/d**; the other six regions reconcile within about 4e-15 mb/d. The full monthly numerical decomposition leaves an unallocated residual below 3e-14 mb/d. These are **arithmetic localizations**, not a causal explanation of the source inconsistency. At Aug 2007 none of USA/CAN/MEX is missing and all use the same verified product/activity/unit. No omitted positive entity, group alias, unit conversion or parsing error explains this positive residual. Adding omitted country production could not remove a positive discrepancy.

Including SCG raises the country sum by 0.012–0.020 mb/d in its 60 valid months and removes the predecessor omission in Europe; it does not solve North America's excess. Its absent 2003 months remain unresolved even though Europe reconciles numerically without them. The US domestic comparison differs by only -0.000323 mb/d in Aug 2007, far too little to account for the 0.910354 residual. Canadian crude-only and CER-equivalent comparisons differ by +0.142222 and -0.036921 mb/d respectively in that month, but are incompatible definitions and cannot be correction factors.

The abrupt disappearance of the North America residual in Jan 2008 is a suspicious source-series boundary. Different aggregate/country revision vintages or definition handling are possible causes; the API supplies no row-level publication/revision dates to establish which country or revision caused it. **Causally explained portion of the maximum residual: none; unresolved source inconsistency: 0.910354 mb/d.** Country values are unchanged. Use EIA's separately published world series as the documented world reference; do not call the historical country sum complete global production. Regional attribution and before/after diagnostics are in `quality_regional_reconciliation.csv`, `quality_world_attribution.csv` and `quality_world_before_after.csv`.

## Missingness and coverage

Reviewed panel: **68,688 country-month rows, 62,135 nonmissing values, 6,553 nulls**. This adds 60 actual predecessor values to the prior 62,075; the 318-month predecessor grid also introduces explicit inapplicable/absent periods. No numerical country value was changed.

| Null classification | Months | Interpretation |
|---|---:|---|
| Leading absent source months | 5,946 | Source availability limits, not zeros |
| Internal absent source months | 37 | Bangladesh and Morocco: Jan–Dec 2003 each; SCG: Jan–Dec 2003; Greece: Nov 2001 |
| Outside EIA statistical entity lifetime | 570 | SRB/MNE 72 each, SSD 144, TLS 36, SCG 246; includes supplied flag-3 nulls and calendar-only outside periods |
| Unresolved supplied nulls within applicable country series | 0 | Prior 324 source-null country values were explicit flag-3 rows, not ordinary unknown production estimates |
| Trailing gaps in applicable current series | 0 | All responsive current country histories end Jun 2026 |

Of 570 lifetime nulls, 550 have original source null-row provenance and 20 are absent calendar rows. Lifetime flags are not inferred zero production and do not establish exact political nonexistence. Detailed per-country summaries, contiguous period ranges, source-presence and boundary interpretations are saved in `quality_missingness_summary.csv`, `quality_missingness_ranges.csv` and `quality_missing_observations.csv`. Leading gaps affect positive producers BLZ, GUY, ISR, JOR, LTU, MRT, NER, SEN and SVN (48 each), TCD (42), TUR (36), TLS (12). Many zero-only geographies also start Jan 2004; no claim of prior zero production follows.

Nineteen priority countries cover Jan 2000–Jun 2026 without applicable missing months; Guyana has 270 supplied monthly observations beginning Jan 2004 and 48 unresolved leading months. A separate bounded official monthly query for GUY, product 57/activity 1/TBPD, Jan 2000–Dec 2003, returned total **0**; an annual query for 2000–2003 also returned no matching observations. This confirms source availability, not a pagination omission. The saved panel's first positive Guyana value is Dec 2019. [EIA's Guyana analysis](https://www.eia.gov/international/analysis/country/GUY) documents production beginning in Dec 2019, but this does not authorize replacing missing 2000–2003 crude/condensate values with zero. All 48 stay null.

## Unusual changes

All **533 flags** remain in the reviewed data. Automatic magnitude ranking, country summaries, calendar-month counts and next-month reversal screening are in `quality_changes_ranked.csv`, `quality_changes_by_country.csv` and `quality_changes_by_calendar_month.csv`. There are 63 near-reversals (next month within 20% of the flagged change magnitude from the prior level); 52 flags occur in January, versus 27–55 in other months. This does not identify a unique January parsing error. Source units and direct TBPD scaling are consistent; adjacent-calendar-month logic prevents changes across missing months. Large relative changes for small producers are sensitivity flags, not deleted outliers.

| Important case | Source change, mb/d | Investigation and disposition |
|---|---:|---|
| Saudi Arabia Mar 2026 | -3.260 | [EIA April release](https://www.eia.gov/pressroom/releases/press586.php) corroborates large regional shut-ins in March; exact country/condensate-inclusive quantities remain retrieved estimates. |
| Saudi Arabia May 2020; Russia May 2020 | -3.050; -1.942 | Pandemic/producer cut context is plausible. Historical supply observations remain separate from policy targets; targets were not collected or substituted. |
| Iraq Mar 2026; UAE Mar 2026 | -2.841; -1.882 | Same official regional disruption context; retain. |
| United States May 2020 | -1.991 | [EIA historical 2020 review](https://www.eia.gov/todayinenergy/detail.php?id=47056) documents collapse and the then-estimated May level near 10.0 mb/d. Domestic current series is lower, demonstrating revision/source-vintage sensitivity. |
| Iraq Jun 2001 / Jul 2001 | -1.972 / +1.249 | [UN pumping suspension report](https://www.un.org/depts/oip/background/latest/wu010605.html) supports disruption context. Export shutdown context is not treated as a production measurement. |
| Iraq Dec 2000 / Apr 2002 | -1.577 / -1.202 | [Official congressional chronology](https://www.govinfo.gov/content/pkg/CHRG-108shrg95026/pdf/CHRG-108shrg95026.pdf) records export suspensions. Magnitudes not independently proven by exports; retained with contextual confidence only. |
| UAE Jun 2026 | +1.490 | [EIA August report](https://www.eia.gov/outlooks/steo/archives/aug26.pdf) historical shut-in table indicates June restart. Its crude-only table differs from this condensate-inclusive series; supports direction/context, not exact quantity. Forecast columns are not ingested. |
| US Feb/Mar 2021 | -1.214 / +1.434 | Winter freeze and recovery plausible; [official EIA weather account](https://www.eia.gov/todayinEnergy/detail.php?id=47896) supplies context rather than exact oil quantities. |
| Saudi Sep/Oct 2019 | -1.350 / +1.350 | [EIA attack/outage account](https://www.eia.gov/TodayinEnergy/detail.php?id=41413) corroborates disruption and restart; retain both. |
| Iraq Mar/Apr 2003 | -1.055 / -1.270 | [Official IEA historical report](https://iea.blob.core.windows.net/assets/c8c659da-ec0f-43ae-b4ef-a9105ad238d6/OMR_2003.pdf) corroborates war-related production collapse; no splicing. |
| Libya Mar 2011 | -1.040 | [EIA Libya analysis](https://www.eia.gov/international/content/analysis/countries_long/Libya/) documents conflict-related production disruptions. |
| US Sep 2005 / Sep 2008 | -0.984 / -1.029 | [EIA hurricane account](https://www.eia.gov/todayinEnergy/detail.php?id=22712) corroborates shut-ins. |
| Venezuela Dec 2002 | -0.935 | [EIA disruption review](https://www.eia.gov/todayinenergy/detail.php?id=730) documents strike effects. |

Saudi Jan 2003 (+1.075) and numerous smaller flags lack individually established causes. The ranked file distinguishes reviewed context from unresolved physical attribution. No evidence supports deleting any of the 533 flags as a parsing/unit error. Nor does this review independently certify every estimate or every political explanation. Some recent country estimates are provisional; later revisions are expected. Use flags as investigation annotations, not model-ready shock classifications.

## U.S. and Canada comparisons

The U.S. API collector had an incorrect `duoarea=RUS` filter, causing a zero-row query. Official returned series metadata confirms **NUS** for MCRFPUS2/EPC0/FPF, MBBL/D. Fixed and live-verified: its entire 1,279-month history was collected separately as `eia_us_api.csv`. A focused Jan 2000 onward diagnostic matched the unchanged XLS exactly over all 319 overlapping months, including July 2026. Neither source replaces the canonical international USA series.

International versus preserved U.S. XLS: 318 overlapping months; range **-0.200903 to +0.284774 mb/d**, mean -0.005557. Largest difference is May 2020: international 10.018774 versus domestic 9.734. International WP27 is exactly the same as USA and supplies no alternative correction. Direct API/XLS agreement rules out XLS parsing/conversion as the cause. The EIA historical 2020 article's approximately 10.0 May estimate is consistent with a retained older international estimate; delayed historical revisions are a supported interpretation, but exact revision lineage is not supplied and therefore remains unproven. Retrieval dates are not publication dates and cannot establish an historical information set.

Canada international minus comparisons: historical StatCan crude-only (194 months) -0.093896 to +0.142222 mb/d; newer StatCan crude-only (126) +0.033893 to +0.187751; CER crude/equivalent (300) -0.388357 to +0.020467. Mean differences are +0.052352, +0.143311 and -0.170915 respectively. Unit arithmetic uses actual calendar days including leap years and the documented cubic-metres/barrel factor.

StatCan crude-only excludes equivalent products, while equivalents can include lease **and plant** condensate plus pentanes; CER crude/equivalent is not established as lease-only. [Statistics Canada table notes](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=2510006301) explicitly caution against directly comparing replacement and historical methodologies. [CER condensate/pentanes discussion](https://rec-cer.gc.ca/en/data-analysis/energy-markets/market-snapshots/2019/market-snapshot-production-condensate-pentanes-plus-reached-all-time-high-in-western-canada-in-2018.html) explains these categories. These differences are not adjustment factors. No incompatible series was spliced, relabeled or added again.

## Implemented fixes, tests and reproduction

Preserve EIA geography types and `dataFlagId`/`dataFlagDescription`, including flag 5 (positive value rounds to zero in display; downloaded precision retained) and flag 11 initialization. Apply documented geography overrides during offline cleaning while retaining the original query/run snapshot. Include only nonoverlapping predecessor quantities. Preserve supplied lifetime-null provenance. Report applicable missingness separately from inactive entities. Reject official regions misclassified as countries and numeric observations contradicting flag-3/lifetime exclusions. Fix domestic U.S. API selector. Generate automated geography/missingness/change/comparison/regional/world diagnostics on each pipeline run; config hashes identify the reviewed cleaning choices. Existing major/change/world charts retain major/minor grids and were visually checked.

Actually run: 13 combined global/credential/quality regression tests; 3 transport tests; national verification of all 10,151 preserved rows and 30 series (continuity, components, conversions, raw hashes); Python compileall; corrected domestic collector and 319-month API/XLS comparison; bounded Guyana queries; repeated complete offline raw replay and validation; baseline hash check for 105 original files. Tests include predecessor/successor nonoverlap, exclusion of duplicate aliases, preserved null provenance, contradictory source flags/region classification rejection and corrected U.S. query parameters. No claim of manual inspection of every row.

Reproduce reviewed tables, diagnostic CSV/JSON and charts from saved raw responses without a key:

```powershell
Set-Location 'C:\Users\admin\OneDrive\WTIGlobalSupply'
python -m src.pipeline global --offline
```

Tests: `python -m unittest src.analysis.test_quality src.analysis.test_global src.analysis.test_credentials`; `python -m src.analysis.verify`. A live `--refresh` obtains a **new** retrieved vintage; it is not a reproduction of this one and may require geography/quality review again. New positive diagnostic geographies without a reviewed region mapping fail rather than silently omit them. The original raw manifest and the current config hashes distinguish source collection from cleaning revisions.

Remaining limitations: North America's pre-2008 aggregate inconsistency; 48 unresolved leading Guyana months and other availability gaps; 37 internal gaps; three metadata entities with no series; unresolved legacy-territory overlap (only zero/nonresponsive quantities); incomplete causal attribution of many change flags; international/domestic U.S. historical revisions and Canadian definition/methodology differences; no transactional multi-page source snapshot guarantee; and no original observation publication-date archive. Current data are **retrieved vintages, not a historical as-of information archive**. Country histories and published EIA world can be explored with these explicit constraints; causal shock labels, closed historical country aggregates and leakage-free backtests require additional evidence.

The proposed future shared schema is documented in [shared_data_output_spec.md](shared_data_output_spec.md). This proposal does not restructure the current module or authorize collecting inventories/forecasts.
