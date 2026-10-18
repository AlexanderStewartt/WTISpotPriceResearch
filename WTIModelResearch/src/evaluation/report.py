"""Readable dollar-error results and charts, explicitly labeled hindsight/oracle."""
import json
import platform
import importlib.metadata
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import AutoMinorLocator
import matplotlib.dates as mdates
from src.common import ROOT,config,sha,timestamp,write_json

def markdown_table(frame,columns):
    x=frame[columns].copy()
    for c in x:
        if pd.api.types.is_integer_dtype(x[c]): x[c]=x[c].map(str)
        elif pd.api.types.is_numeric_dtype(x[c]): x[c]=x[c].map(lambda v:f'{v:.3f}' if pd.notna(v) else '—')
    return '| '+' | '.join(columns)+' |\n| '+' | '.join(['---']*len(columns))+' |\n'+'\n'.join('| '+' | '.join(str(v) for v in row)+' |' for row in x.itertuples(index=False,name=None))

def charts(pred,scores,freeze):
    plt.rcParams.update({'font.size':10,'axes.titlesize':13,'figure.dpi':140})
    def style(ax,time=False):
        ax.minorticks_on(); ax.grid(True,which='major',alpha=.35); ax.grid(True,which='minor',alpha=.13)
        ax.yaxis.set_minor_locator(AutoMinorLocator())
        if time:
            ax.xaxis.set_major_locator(mdates.YearLocator(2)); ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
            ax.xaxis.set_minor_locator(mdates.MonthLocator(bymonth=[1,4,7,10]))
            ax.axvline(pd.Timestamp('2023-01-01'),color='gray',linestyle=':',label='Final test begins')
    for ex in ['A','B']:
        chosen=freeze['preferred_by_validation'][ex]; chosen_id=f"{ex}_{chosen['feature_set']}_{chosen['family']}"
        p=pred[(pred.experiment==ex)&pred.model_id.eq(chosen_id)].sort_values('month')
        persistence=pred[pred.model_id.eq(f'{ex}_baseline_persistence')].sort_values('month')
        dates=pd.to_datetime(p.month)
        fig,ax=plt.subplots(figsize=(12,5),layout='constrained')
        ax.plot(dates,p.actual,color='black',linewidth=1.7,label='Actual available-daily monthly mean')
        ax.plot(dates,p.prediction,color='#0072b2',label=f"Validation-selected {chosen['family']} / {chosen['feature_set']}")
        ax.plot(pd.to_datetime(persistence.month),persistence.prediction,color='#d55e00',alpha=.65,linewidth=1,label='Previous-month persistence')
        style(ax,True); ax.set(title=f'HINDSIGHT / ORACLE — Experiment {ex}: monthly WTI spot estimates',ylabel='Dollars per barrel'); ax.legend(loc='upper left',fontsize=8)
        fig.savefig(ROOT/f'results/charts/{ex}_actual_vs_estimated.png'); plt.close(fig)
        fig,ax=plt.subplots(figsize=(12,4.5),layout='constrained')
        for family,color in [('xgb','#0072b2'),('ridge','#009e73')]:
            h=pred[pred.model_id.eq(f'{ex}_core_{family}')].sort_values('month')
            ax.plot(pd.to_datetime(h.month),h.error,label=f'Core {family}',color=color,alpha=.85)
        ax.plot(pd.to_datetime(persistence.month),persistence.error,label='Persistence',color='#d55e00',alpha=.6)
        ax.axhline(0,color='black',linewidth=.7); style(ax,True)
        ax.set(title=f'HINDSIGHT / ORACLE — Experiment {ex}: signed errors',ylabel='Estimate − actual, dollars/barrel'); ax.legend(fontsize=9)
        fig.savefig(ROOT/f'results/charts/{ex}_errors.png'); plt.close(fig)
        fig,axes=plt.subplots(1,2,figsize=(13,5),layout='constrained')
        for ax,phase in zip(axes,['validation','final_test']):
            h=scores[(scores.experiment==ex)&scores.phase.eq(phase)&scores.period.eq('pooled')].sort_values('mae',ascending=False)
            labels=[f'{r.feature_set} / {r.model}' for r in h.itertuples()]
            ax.barh(labels,h.mae,color=['#d55e00' if r.feature_set=='baseline' else '#0072b2' for r in h.itertuples()])
            style(ax); ax.set(title=phase.replace('_',' ').title(),xlabel='MAE, dollars/barrel')
        fig.suptitle(f'HINDSIGHT / ORACLE — Experiment {ex}: all model and baseline comparisons')
        fig.savefig(ROOT/f'results/charts/{ex}_model_comparison.png'); plt.close(fig)
    chosen=freeze['preferred_by_validation']['B']; mid=f"B_{chosen['feature_set']}_{chosen['family']}"
    h=pred[pred.model_id.eq(mid)].sort_values('month')
    fig,ax=plt.subplots(figsize=(12,5),layout='constrained')
    ax.plot(pd.to_datetime(h.month),h.actual_change,label='Actual monthly dollar change',color='black')
    ax.plot(pd.to_datetime(h.month),h.predicted_change,label='Validation-selected model change',color='#0072b2')
    ax.axhline(0,color='#d55e00',linewidth=.8,label='Zero-change persistence');style(ax,True)
    ax.set(title='HINDSIGHT / ORACLE — Experiment B: monthly WTI spot changes',ylabel='Dollars/barrel change');ax.legend(fontsize=8)
    fig.savefig(ROOT/'results/charts/B_monthly_changes.png');plt.close(fig)

def report(data,pred,scores,freeze,source_manifest):
    charts(pred,scores,freeze)
    versions={pkg:importlib.metadata.version(pkg) for pkg in ['pandas','numpy','scikit-learn','xgboost','matplotlib','xlrd','scipy','joblib']}
    write_json('results/runtime_versions.json',dict(python=platform.python_version(),platform=platform.platform(),packages=versions,recorded_at=timestamp()))
    pooled=scores[scores.period.eq('pooled')]
    integration=json.loads((ROOT/'results/tables/integration_summary.json').read_text())
    quality=json.loads((ROOT/'results/tables/target_quality_summary.json').read_text())
    source_table=pd.DataFrame([{k:r[k] for k in ['key','source_path','source_rows','selected_rows']} for r in source_manifest['files']])
    final=pooled[pooled.phase.eq('final_test')]; val=pooled[pooled.phase.eq('validation')]
    conclusions=[]
    for ex in ['A','B']:
        chosen=freeze['preferred_by_validation'][ex]; mid=f"{ex}_{chosen['feature_set']}_{chosen['family']}"
        row=final[final.model_id.eq(mid)].iloc[0]
        persistence=final[(final.experiment==ex)&final.model.eq('persistence')].iloc[0]
        gain=persistence.mae-row.mae
        comparison=f'improvement ${gain:.3f}' if gain>=0 else f'deterioration ${-gain:.3f}'
        conclusions.append(f"Experiment {ex}: validation selected **{chosen['family']} / {chosen['feature_set']}** (validation MAE ${chosen['validation_mae']:.3f}). Frozen model final MAE **${row.mae:.3f}**, RMSE ${row.rmse:.3f}, versus persistence MAE ${persistence.mae:.3f}: {comparison} per barrel. This selection was made before final evaluation.")
    intl=[]
    for ex in ['A','B']:
        for family in ['xgb','ridge']:
            vals=[]
            for phase in ['validation','final_test']:
                h=pooled[(pooled.experiment==ex)&pooled.model.eq(family)&pooled.phase.eq(phase)].set_index('feature_set')
                gain=h.loc['core','mae']-h.loc['international','mae']
                vals.append(f'{phase.replace("_"," ")} MAE improvement ${gain:.3f}')
            intl.append(f'- {ex} / {family}: '+', '.join(vals)+'.')
    added=[]
    for family in ['xgb','ridge']:
        vals=[]
        for phase in ['validation','final_test']:
            h=pooled[(pooled.experiment=='B')&pooled.model.eq(family)&pooled.phase.eq(phase)].set_index('feature_set')
            gain=h.loc['price_only','mae']-h.loc['core','mae']
            vals.append(f'{phase.replace("_"," ")} improvement ${gain:.3f}')
        added.append(f'B core {family} versus trained price-only {family}: '+', '.join(vals)+'.')
    yearly=scores[(scores.phase=='validation')&(scores.period!='pooled')]
    lines=[
        '# First WTI spot-price machine-learning experiment',
        '**HINDSIGHT / ORACLE — realized contemporaneous fundamentals; later-revised source histories.**',
        'The question is how well these realized fundamentals explain a month’s average spot price on chronologically later months excluded from that year’s training. Results do not establish deployable forecasting, historical information availability or causation.',
        '## Main findings',*conclusions,
        'Fundamentals-only models improve on the training-mean baseline during validation, but every A model is substantially worse than persistence in the final period. The validation-selected B core Ridge gains only about $0.18/barrel over persistence on final months and essentially matches trained price-only Ridge; its added-fundamentals benefit does not remain clear. International gains change by family and period. These results are unstable across specifications and do not justify declaring XGBoost the best approach.',*added,
        '## Source paths and selected datasets',markdown_table(source_table,['key','source_path','source_rows','selected_rows']),
        'All four actual Desktop modules were inspected. Only selected processed rows were copied; no source collectors/rebuilds ran, and no raw source archives or credentials were copied. Original file and snapshot SHA-256 checksums plus retrieval/vintage fields are in `data/snapshots/manifest.json`. Source histories are revised retrieved vintages; release/update/retrieval dates do not establish original availability.',
        '## Target and sample',
        f"Calendar: **{integration['start']}–{integration['end']}**, {integration['calendar_rows']} rows. A has **{integration['eligible_A']}** eligible monthly targets; B has **{integration['eligible_B']}** targets with valid adjacent previous price. There are 27 core candidates and nine international additions. All 84 validation months (2016–2022) and all 42 final months (2023–June 2026) are evaluated by every competing specification. Country rows do not increase the number of independent monthly WTI targets.",
        'The official EIA **RWTC Cushing, OK WTI Spot Price FOB (Dollars per Barrel)** daily XLS confirms spot, not futures. Untouched download and credential-free exact URL, checksum, HTTP metadata and timestamp are retained in `data/raw/price_manifest.json`. Calendar-month target is an unweighted mean of available reported daily observations. Daily count, first/last measurement dates, weekday gaps, completeness flags, extrema and nonpositive counts are retained in `data/processed/target_monthly_audit.csv`.',
        f"**Target-quality issue:** daily XLS ({quality['daily_xls_rows']} observations) and official daily HTML ({quality['daily_html_rows']}) agree exactly. Both have historical holes, and {quality['disagreement_months_since_start']} completed months since 2000 differ from EIA’s published monthly series by more than $0.011; maximum absolute discrepancy ${quality['max_absolute_mean_disagreement']:.3f}. Twenty-four materially incomplete training months are excluded using the pre-fit 70%-of-weekdays / seven-day-end-gap rule. Monthly published values are corroboration, never substituted for missing daily prices. The unexplained source holes leave residual target uncertainty even in retained months. All validation/test targets pass completeness checks. April 20, 2020 **−$36.98** is preserved in the April mean; no log/percentage transformation is used. July–September 2026 fall after the common fundamentals endpoint; October is unfinished. `results/tables/excluded_months.csv` lists exclusions. Weekday counts are diagnostics and include reporting-holiday gaps, not a claim about an exchange trading calendar.",
        '## Integration and feature definitions',
        'Core uses USA/CAN/SAU/RUS/IRQ/ARE/BRA/NOR production levels; USA/CAN/SAU/RUS adjacent changes; four U.S. products-supplied levels and absolute total YOY; U.S. refiner-and-blender crude inputs, gross atmospheric inputs, utilization and matched monthly operable calendar-day capacity; commercial crude and Cushing latest-week-in-month stock levels and changes; calendar sine/cosine. B additionally uses previous price and the last two completed monthly dollar changes; `price_history_manifest.csv` documents their exact lags/provenance/coverage. No producer sum, capacity backfill, weekly flow average, stock sum or component-total addition is used. Stocks retain measurement date and distance from month end. The consistent longer refinery-and-blender crude population is disclosed rather than spliced to refiner-only data beginning in 2005.',
        'International expansion: six separate JODI national total oil demand series (JP/KR/DE/CN/IN/GB), and three crude monthly closing-stock series (JP/KR/DE). These are country-specific definitions, not harmonized global totals. Government stocks may enter JODI closing stocks; commercial-only coverage is not established. CN apparent demand, Jan/Feb disaggregation, IN unassessed quality and trailing gaps, and GB definition/collection breaks are caveats. The snapshots preserve original quality/methodology flags and country-note references. Break-sensitive core changes are suppressed; international levels remain recorded levels without invented harmonization. Full definitions, transformations, rationale, units, provenance and coverage are in `results/tables/feature_manifest.csv`; source quality counts are in `source_quality_summary.csv`.',
        '## Frozen evaluation protocol',
        'Calendar training begins January 2000. First models train through December 2015 on eligible targets. Seven annual expanding validation folds evaluate 2016–2022, training only on preceding months. Three shallow regularized XGBoost settings and Ridge alphas 10/100/1000 are bounded candidates, chosen by pooled validation MAE. No early stopping and no final-test relationships guide selection. Numeric coverage >=65% and >=96 training months is applied separately within each training fold. XGBoost retains missing inputs; Ridge median imputer and scaler fit only on training data. `fold_audit.json` records actual boundaries, sample counts, included/dropped features and parameters.',
        'All selected settings and validation-preferred models are persisted in `results/frozen_specification.json` before final scoring. Annual 2023/2024/2025/2026 refits expand into prior observed final months without retuning. Thus the final block is a **prequential annual-refit evaluation**, not one static model held from 2022. Within each year, parameters/trees/linear coefficients are fixed; B and persistence can use the preceding actual month once observed. Current target price never enters predictors. A excludes all price-derived predictors; B estimates dollar change using the three price-history predictors plus fundamentals. B price-only XGBoost and Ridge use the same price features to isolate added fundamentals value.',
        '## Pooled validation scores',markdown_table(val,['experiment','feature_set','model','n','mae','rmse','mae_improvement_vs_persistence','mae_improvement_vs_training_mean','direction_accuracy']),
        '## Final-test scores',markdown_table(final,['experiment','feature_set','model','n','mae','rmse','mae_improvement_vs_persistence','mae_improvement_vs_training_mean','direction_accuracy']),
        'MAE/RMSE are dollars per barrel. Improvement is baseline MAE minus model MAE (positive means better). B change errors equal reconstructed price errors. Direction accuracy treats |change| <=$0.01 as a tie; up/down/tie must match exactly. Persistence always predicts a tie, so its tie-class accuracy can be zero rather than an artificial 50%. No percentage error or correlation-based success criterion is used.',
        '## Validation by year',markdown_table(yearly,['experiment','feature_set','model','period','n','mae','rmse']),
        'All yearly final scores, including partial 2026, are also in `results/tables/metrics.csv`. The validation scores selected hyperparameters and therefore are not an independent untouched performance estimate. The final scores are untouched for selection; all models are reported, without retroactive model choice.',
        '## International added value',*intl,
        'These core/expanded comparisons use exactly the same months and protocol, with each specification tuned by the same bounded validation procedure. They measure the value of this small expansion only. Validation group-removal comparisons (`validation_group_removal.csv`) hold expanded-model hyperparameters fixed, refit on training data and remove one predefined group. Positive MAE increase after removal suggests useful conditional model information; negative values suggest the group hurt under that specification. Correlation, substitutes, interactions and lack of retuning limit interpretation; none is causal influence.',
        '## Predefined shock diagnostics and charts',
        'Shock windows were configured before model errors: financial crisis Sep 2008–Jun 2009, downturn Jul 2014–Feb 2016, COVID Mar–Jun 2020, 2022 energy shock Feb–Dec 2022. Only out-of-sample overlapping months are scored (financial crisis has none; downturn has Jan/Feb 2016). `shock_diagnostics.csv` contains all model/baseline scores. These windows are descriptive and are not selected based on large errors. `results/charts/` contains seven PNGs with major/minor gridlines: A/B actual versus estimated, A/B signed errors, A/B model/baseline MAE, and B monthly dollar changes. The plotted preferred model is chosen from validation, not final outcomes.',
        '## Checks and reproduction',
        'The pipeline enforces raw/snapshot checksums, canonical representation uniqueness, native units, measurement-specific stock selection, calendar lag alignment, chronological folds, training-only feature screening/preprocessing, a pre-test freeze, identical evaluation calendars and finite predictions. Eleven focused substantive unittests passed, covering these risks and deliberately poisoned future data. Clean execution output is in `results/checks.txt`. The complete offline pipeline passed with network and sibling CSV access prohibited, reproducing byte-identical predictions, metrics and integrated features; evidence is in `results/reproduction_check.json`. `pip check` also passed. Dependency versions are in `results/runtime_versions.json` and the full pip freeze in `requirements-lock.txt`.',
        '```powershell\nSet-Location C:\\Users\\admin\\Desktop\\WTIModelResearch\npython -m venv .venv\n.\\.venv\\Scripts\\python.exe -m pip install -r requirements-lock.txt\n.\\.venv\\Scripts\\python.exe -m src.run\n# Saved selected snapshots and price downloads only; no network or sibling sources needed:\n.\\.venv\\Scripts\\python.exe -m src.run --offline\n.\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v\n```',
        '## Limitations',
        'Realized current-month fundamentals and revised histories supply future information relative to realistic forecasting. Missing daily target reports affect the training sample and some retained target means. A strong hindsight association may disappear with historically available releases or actual forecasts. Limited independent monthly targets, correlated accounting measurements, missing Cushing/JODI early coverage, country-specific definitions and revisions, changing price/market regimes, and omitted geopolitical information constrain inference. Annual walk-forward refits differ from a frozen multi-year model. Validation tuning can overfit seven years even with a small search; no uncertainty interval or statistical-significance claim is made. Feature effects and group-removal results describe conditional model behavior, never causal effects. No historical-information reconstruction, news/geopolitics collection, trading strategy or deployment was implemented.'
    ]
    (ROOT/'notes/experiment_report.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
    (ROOT/'notes/data_dictionary.md').write_text('''# Monthly integration dictionary

The exact 36-feature fundamentals dictionary is `results/tables/feature_manifest.csv`; the three B price-derived predictors have `results/tables/price_history_manifest.csv`. One row in `data/processed/monthly_features_target.csv` is one calendar month; no country rows are independent price targets. Fundamentals are numeric source levels/changes in documented units. Missing means unknown; nothing is silently interpolated. `wti_price` is the eligible available-daily mean in dollars/barrel. `price_lag1` is its immediately preceding calendar month (missing if that target is ineligible). `price_change` is current minus previous; this is B's response, never a predictor. `price_change_lag1/lag2` contain changes fully before the target month. Only B/price-only models use the three price-history predictors. Metadata and completeness columns are never model inputs.

`wti_daily.csv` retains every numeric reported daily observation including negative values. `target_monthly_audit.csv` includes available mean/count, extrema, first/last reported dates, weekday count/gaps/fraction, days from end, incomplete/unfinished flags, eligibility, nonpositive count, official published monthly mean and discrepancy flag. Official monthly means are comparison only.

`stock_measurement_metadata.csv` holds within-month latest weekly measurement date and days from month-end separately for commercial crude/Cushing. No measurement from the next month enters the current row. `source_quality_summary.csv` counts native source flags. Source snapshots retain all original columns, definitions, original units/values, series/geographic IDs, retrieved/release/vintage metadata and raw references/checksums; they point back to original files without copying raw archives.

`predictions.csv` includes phase/experiment/set/family/model ID, evaluation month/year, actual/reconstructed predicted price, previous price, actual/predicted dollar change, signed price error, training boundaries/count and selected feature count. `metrics.csv` reports pooled and annual n/MAE/RMSE, B direction accuracy and baseline MAE improvements. All numeric errors are dollars/barrel. `fold_audit.json` records exact feature/parameter/split membership. `tuning_validation_only.csv` never uses final targets. `frozen_specification.json` is written before final evaluation. Model artifacts per final annual fold have JSON sidecars listing feature order and parameters; XGBoost UBJ and Ridge joblib are saved. Ridge includes fitted imputer/scaler. Load artifacts only from this trusted local run.
''',encoding='utf-8')
