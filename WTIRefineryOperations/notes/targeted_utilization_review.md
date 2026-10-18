# Targeted utilization review — 2026-10-10

Reviewed all five post-2000 monthly flags, all Rocky Mountain/PADD4: 2002-06, 2005-02, 2005-11, 2006-01 and 2007-11. Fresh official XLS downloads of PET.MGIRIP42.M, PET.MOCLEP42.M and PET.MOPUEP42.M exactly match the existing reported values. Sourcekey, measurement labels, geography and units were verified by the workbook parser. No parsing error or current-versus-stored revision was found. Untouched fresh sources and definition evidence are in data/raw/utilization_review/; the index supports offline replication.

Official definition evidence: https://www.eia.gov/dnav/pet/TblDefs/pet_pnp_unc_tbldef2.asp defines utilization as gross input / operable calendar-day capacity; source EIA-810 and independent rounding are explicit. Numerator is gross atmospheric distillation input, not crude net inputs. Capacity is operable, not operating or stream-day. No annual denominator is substituted. Rates are thousand barrels/day and thousand barrels/calendar day; published utilization is percent.

|Month|Gross kb/d|Capacity kb/calendar day|Published %|Ratio minus published, pp|
|---|---:|---:|---:|---:|
|2002-06|558|576|96.7|+0.175000|
|2005-02|537|588|91.5|-0.173469|
|2005-11|541|588|92.2|-0.193197|
|2006-01|571|596|96.0|-0.194631|
|2007-11|544|598|90.8|+0.169900|

Each published rate interval overlaps the ratio interval allowing +/-0.5 thousand b/d in each displayed input/capacity and +/-0.05 percentage points in utilization. Thus all five are compatible with ordinary independent nearest rounding. This is a sensitivity calculation, not recovery of unrounded internal values or proof of the specific historical rounding algorithm. Retain values and original flags; no correction to reported data is justified. Historical source revisions remain possible but are not established by current histories.

The earlier documentation understated the historical residual range: PADD4 1997-08 is 509 / 520 * 100 - 98.8 = -0.915385 percentage points. This exceeds that nearest-rounding envelope and remains an unresolved source inconsistency/definition-or-revision review item; do not dismiss it as rounding. The 15 flagged monthly residuals span -0.915385 to +0.175000 pp. No exhaustive review of other flags was performed.

Results: data/processed/targeted_utilization_review.csv. Synthetic regression tests exercise these rounding envelopes separately from live verification. Latest histories, derived measures, validation outputs and charts are unchanged.
