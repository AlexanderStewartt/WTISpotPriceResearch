"""Read-only reference documentation/coverage inspection; no collectors imported."""
from pathlib import Path
import pandas as pd
from src.common import ROOT,config,sha,timestamp,write_json

FILES={
 'WTIGlobalSupply':['AGENTS.md','README.md','notes/handoff.md','notes/data_dictionary.md','notes/global_quality_review.md','data/processed/global_country_coverage.csv','data/processed/global_quality_summary.json','src/cleaning/global_panel.py'],
 'WTIGlobalInventory':['AGENTS.md','README.md','notes/handoff.md','notes/data_dictionary.md','notes/coverage.md','notes/jodi_data_dictionary.md','notes/jodi_validation.md','data/processed/coverage.csv','data/processed/international/coverage.csv','data/processed/international/methodology_events.csv','src/cleaning/inventory.py','src/cleaning/jodi.py'],
 'WTIRefineryOperations':['AGENTS.md','README.md','notes/handoff.md','notes/data_dictionary.md','notes/targeted_utilization_review.md','data/processed/coverage.csv','notes/validation_summary.json','src/cleaning/normalize.py'],
 'WTIGlobalDemand':['AGENTS.md','README.md','notes/handoff.md','notes/data_dictionary.md','notes/finishing_report.md','notes/priority_country_definitions.md','notes/jodi_priority_coverage.csv','notes/jodi_research_screen.csv','src/collectors/eia.py','src/analysis/derived.py']
}
def inspect():
    records=[]; missing=[]
    for module,files in FILES.items():
        for relative in files:
            path=Path(config('sources')['desktop_root'])/module/relative
            if not path.exists():
                missing.append(str(path));continue
            contents=path.read_text(encoding='utf-8-sig')
            record=dict(module=module,path=str(path),sha256=sha(path),bytes=path.stat().st_size,lines=len(contents.splitlines()))
            if path.suffix=='.csv':
                d=pd.read_csv(path,low_memory=False)
                record.update(rows=len(d),columns=d.columns.tolist())
            else:
                record['sections']=[line for line in contents.splitlines() if line.startswith('#')][:35]
            records.append(record)
    write_json('results/source_inspection_manifest.json',dict(inspected_at=timestamp(),read_only=True,files=records,absent_optional_files=missing))
    print(f'Inspected {len(records)} read-only reference files; absent optional files: {len(missing)}')

if __name__=='__main__':inspect()
