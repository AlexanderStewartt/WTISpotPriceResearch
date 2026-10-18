"""Discover exact EIA IDs from published tables before downloading histories."""
import re,json
from urllib.parse import urljoin
import yaml
from .store import ROOT,Store
REGIONS=[('US','U.S.','nus'),('PADD1','East Coast','r10'),('PADD2','Midwest','r20'),('PADD3','Gulf Coast','r30'),('PADD4','Rocky Mountain','r40'),('PADD5','West Coast','r50')]
DEFINITIONS={
 'crude_inputs_refiner_blender':'Refinery and blender net input of crude oil; separate reporting population from refiner-only inputs.',
 'crude_inputs':'Refiner net input of crude oil; includes crude fed to distillation and other refinery processing units; excludes other feedstocks.',
 'gross_inputs':'Gross input to atmospheric crude oil distillation units, including crude and other eligible liquid feedstocks.',
 'utilization':'Published gross atmospheric distillation input divided by applicable operable calendar-day capacity, in percent.',
 'operable_capacity':'Operating plus qualifying idle atmospheric crude oil distillation capacity, calendar-day basis.',
 'operable_capacity_stream':'Operating plus qualifying idle atmospheric crude oil distillation capacity, stream-day basis.'}
def discover(store):
 specs=[]
 for gid,name,geo in REGIONS:
  for table,freq,selection in [('wiup','W',{'crude_inputs':0,'gross_inputs':1,'operable_capacity':2,'utilization':3}),('unc','M',{'gross_inputs':0,'operable_capacity':1,'utilization':4}),('inpt2','M',{'crude_inputs':1}),('inpt','M',{'crude_inputs_refiner_blender':1}),('cap1','A',{'operable_capacity':3,'operable_capacity_stream':6})]:
   tail=f'dc_{geo}_mbbl_m' if table=='inpt2' else (f'dc_{geo}_mbblpd_m' if table=='inpt' else f'dcu_{geo}_{freq.lower()}')
   url=f'https://www.eia.gov/dnav/pet/pet_pnp_{table}_{tail}.htm'
   b,e=store.get(url);text=b.decode(errors='replace')
   ids=re.findall(r'LeafHandler\.ashx\?n=PET&s=([^&"\']+)&f='+freq,text)
   if len(ids)<=max(selection.values()):raise ValueError(f'Series discovery failed: {table} {gid}')
   for measurement,index in selection.items():
    sid=ids[index]
    specs.append(dict(geographic_id=gid,geographic_name=name,geographic_level='national' if gid=='US' else 'PADD',measurement=measurement,definition=DEFINITIONS[measurement],frequency={'W':'weekly','M':'monthly','A':'annual'}[freq],series_id='PET.'+sid+'.'+freq,sourcekey=sid,download_url=f'https://www.eia.gov/dnav/pet/hist_xls/{sid}{freq.lower()}.xls',metadata_url=url,metadata_raw=e['raw_file'],metadata_sha256=e['sha256'],capacity_basis='stream_day' if measurement.endswith('_stream') else ('calendar_day' if measurement=='operable_capacity' else ''),vintage_class='latest_history'))
 (ROOT/'config/sources.yaml').write_text(yaml.safe_dump({'source':'EIA','series':specs},sort_keys=False),encoding='utf-8')
 lines=['# Source inventory','', 'Exact IDs and URLs were discovered from official EIA tables before full collection. See `config/sources.yaml` and `data/processed/coverage.csv` for verified series-level coverage.','', '|Geography|Frequency|Measurement|Series ID|Official download|','|---|---|---|---|---|']
 lines += [f"|{s['geographic_id']}|{s['frequency']}|{s['measurement']}|{s['series_id']}|{s['download_url']}|" for s in specs]
 (ROOT/'notes/source_inventory.md').write_text('\n'.join(lines)+'\n\n'+ASSESSMENT,encoding='utf-8')
 return specs
ASSESSMENT='''## Definitions and access
Public DNAV XLS downloads require no credentials and contain full histories, not paginated responses. The documented optional API bridge is `https://api.eia.gov/v2/seriesid/{series_id}`; it requires local EIA_API_KEY. API data pages use offset/length and a 5,000-row limit; the implementation checks total and unique periods. No authenticated API request was verified in this run.

Weekly WPSR observations are weekly estimates labeled by week ending (normally Friday). Monthly PSM histories are survey-based reported/revised monthly observations; YYYY-MM is the month, not a release date. Annual capacity is as of January 1, not an annual average. Preserve earlier observations and source gaps. Current histories can be revised; retrieval snapshots do not recover original vintages.

Flow and weekly/monthly capacity downloads use thousand barrels/day, converted by /1000 to million barrels/day. Annual capacity uses barrels/calendar day or barrels/stream day, converted by /1,000,000 and kept separate. Percent is unchanged. Operating and idle capacity columns are not collected as operable capacity substitutes. Planned capacity is excluded.

Crude input and gross distillation input are distinct. Gross includes other feedstocks; crude net input can include other processing units. Operable includes operating plus idle capacity available within 30 days, or repairable within 90 days. Calendar-day capacity allows normal downtime and constraints; stream-day is optimal continuous throughput. Monthly utilization uses gross inputs / operable calendar-day capacity. Weekly uses latest reported monthly operable capacity with unrounded inputs. Published percentages can therefore differ slightly from ratios using displayed rounded numbers. Rates above 100% are retained, not treated as physical outages or spare capacity.

National geography is 50 states and DC; the five PADDs partition that geography. Never add national and PADD totals, or sum percentages. Capacity report survey scope includes possessions, but these DNAV national/PADD series are the 50-state/DC aggregate; do not substitute broad individual-refinery workbook totals.

Sources inspected: [API documentation](https://www.eia.gov/opendata/documentation.php), [weekly definitions](https://www.eia.gov/dnav/pet/TblDefs/pet_pnp_wiup_tbldef2.asp), [monthly definitions](https://www.eia.gov/dnav/pet/TblDefs/pet_pnp_unc_tbldef2.asp), [WPSR notes](https://www.eia.gov/petroleum/supply/weekly/pdf/appendixb.pdf), [PSM notes](https://www.eia.gov/petroleum/supply/monthly/pdf/psmnotes.pdf), [capacity report and archives](https://www.eia.gov/petroleum/refinerycapacity/index.php).

## Releases, revisions and methodology
Do not assign routine release schedules to observations. Latest-history release dates stay null; report-level dates are saved only when verified in report text. WPSR estimates and monthly revisions are distinct. No exhaustive historical definition-change audit is claimed; all records carry methodology_review_status=not_exhaustively_reviewed. Source gaps, unusual ranges and material changes are recorded in validation outputs for review, never automatically corrected. See archive pilot and decisions for recovered vintage evidence. Annual reports publish months after January 1; availability is release date only when verified.

## International and later scope
[JODI Oil downloads](https://www.jodidata.org/oil/database/data-downloads.aspx) offer monthly country/product/flow observations from 2002 onward. Refinery intake needs checks against the JODI manual, country reporting completeness, crude versus total-feed definitions, unit conversions and status flags before integration. The [official overview](https://www.jodidata.org/oil/database/overview.aspx) establishes January 2002 onward; the [official FAQ](https://www.jodidata.org/about-jodi/faqs.aspx) describes roughly 80 reporting countries/economies. The [JODI manual](https://www.jodidata.org/_resources/files/downloads/manuals/jodi-oil-2nd-manual.pdf) treats intake as actual refinery throughputs rather than deliveries and documents country deviations involving condensate, NGL and feedstocks. Coverage varies by country and reporting month; it is not a global census. International collection is not implemented. Later: product output, event-evidenced outages/maintenance and crack spreads. Recommended next step: expand archived WPSR/PSM release vintages.
'''
