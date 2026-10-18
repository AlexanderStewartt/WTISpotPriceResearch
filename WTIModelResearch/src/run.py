import argparse
from src.common import ROOT,sha,write_json,timestamp
from src.integration.snapshots import prepare
from src.integration.target import build
from src.features.build import build as build_features
from src.modeling.experiment import run
from src.evaluation.report import report

def main():
    parser=argparse.ArgumentParser(description='WTI HINDSIGHT / ORACLE integration, training, evaluation and report')
    parser.add_argument('--offline',action='store_true',help='Use checksum-verified local snapshots/downloads; no source workspace or network reads')
    args=parser.parse_args()
    sources=prepare(args.offline)
    target=build(args.offline)
    data,core,expanded,manifest=build_features(target)
    print(f'Integrated {len(data)} calendar months; {data.wti_price.notna().sum()} eligible price targets; {len(core)} core / {len(expanded)} expanded candidates',flush=True)
    predictions,scores,freeze=run(data,core,expanded,manifest)
    report(data,predictions,scores,freeze,sources)
    # Source integrity is checked in online mode only; an offline rerun is standalone.
    if not args.offline:
        for s in sources['files']:
            if sha(s['source_path'])!=s['source_sha256']: raise ValueError('Read-only source integrity changed')
    write_json('results/run_summary.json',dict(completed_at=timestamp(),offline=args.offline,source_integrity_checked=not args.offline,predictions_sha256=sha(ROOT/'results/tables/predictions.csv'),metrics_sha256=sha(ROOT/'results/tables/metrics.csv'),evaluation_rows=len(predictions)))
    print('Completed: notes/experiment_report.md',flush=True)

if __name__=='__main__': main()
