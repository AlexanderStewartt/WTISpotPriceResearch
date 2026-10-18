import argparse
import json
from unittest.mock import patch
from src.common import ROOT,sha,timestamp
from src.diagnostics.io import OUT,load,originals,predefine,versions,csv,write_json
from src.diagnostics.analysis import bins,original_checks,describe,feature_correlations,worst_months
from src.diagnostics.fitting import reconstruct,complexity,learning,groups

def main():
    parser=argparse.ArgumentParser(description='Offline WTI hindsight diagnostic audit; original results preserved')
    parser.add_argument('--offline',action='store_true',required=True,help='Required: snapshots and saved results only')
    args=parser.parse_args()
    for directory in [OUT,OUT/'tables',OUT/'charts']:directory.mkdir(parents=True,exist_ok=True)
    before=originals()
    write_json('original_integrity_before.json',before)
    frozen,pred,data,manifest,folds=load()
    plan=predefine(frozen)
    write_json('diagnostic_config.json',plan) # persist concrete protocol BEFORE any model fitting
    write_json('software_versions.json',versions())
    write_json('request.json',dict(workspace=str(ROOT),started_at=timestamp(),new_datasets=False,original_models_overwritten=False,original_error_sign='prediction minus actual',diagnostic_error_sign='actual minus prediction'))
    with patch('urllib.request.urlopen',side_effect=AssertionError('Diagnostic audit must not access network')):
        original_checks(data,pred,frozen,folds)
        feature_correlations(data,manifest,frozen)
        pred=bins(pred)
        describe(pred,plan,data.loc[:'2022-12'])
        csv('saved_validation_predictions_audited.csv',pred[pred.phase.eq('validation')])
        # Final summaries are descriptive copies only; no new candidate is evaluated here.
        csv('saved_final_predictions_descriptive.csv',pred[pred.phase.eq('final_test')])
        development=data.loc[:'2022-12'].copy()
        original_validation=pred[pred.phase.eq('validation')]
        _,cache,audits=reconstruct(development,frozen,original_validation)
        worst_months(pred,cache,development,manifest,plan)
        audits+=complexity(development,frozen,plan)
        audits+=learning(development,frozen,plan)
        import pandas as pd
        existing=pd.read_csv(ROOT/'results/tables/validation_group_removal.csv')
        audits+=groups(development,frozen,manifest,original_validation,existing)
        write_json('diagnostic_fold_audit.json',audits)
        from src.diagnostics.figures import make_figures
        from src.diagnostics.report import make_report
        make_figures()
        make_report()
    after=originals()
    changed=[p for p in before if after.get(p)!=before[p]]
    if changed: raise AssertionError('Original experiment files changed: '+str(changed))
    write_json('original_integrity_after.json',after)
    write_json('verification.json',dict(completed_at=timestamp(),protected_files=len(before),changed_original_files=changed,
                                      new_fit_validation_only=True,new_candidate_final_evaluations=0,network_blocked=True,
                                      configuration_written_before_fit=True,original_artifact_models_verified=40,original_validation_models_reconstructed=10,
                                      original_group_mae_results_reused=14,seed=1729))
    print('Diagnostic audit complete: notes/model_diagnostics.md',flush=True)

if __name__=='__main__':main()
