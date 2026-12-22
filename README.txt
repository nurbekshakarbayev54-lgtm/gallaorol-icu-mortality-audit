ICU mortality at hour six | Statistical verification | 22 December 2026

Scope
This archive contains aggregate outputs and the programs used to analyse stored probabilities. It excludes individual records, linkage keys, model weights and clinical source documents. The US benchmark results were available as archived summaries. These scripts neither train a model nor score patients.

Aggregate verification
Extract all files to one directory. In that directory run
    python verify_aggregates.py
Only Python's standard library is required. The script checks totals, estimates reconstructed from risk-group contributions, source/age/sex partitions, workload, timing, prior matches, corrections and exclusions. These checks assess internal arithmetic. They cannot verify source charts, selection, authorship or the model checkpoint.

Reanalysis with separately authorized study files
Use a private working copy. These calls overwrite JSON outputs in the current directory. The names below are aliases. See Supplement S4 for workbook digests. The pre-revision digest is in history.json. Additional digests are in input_checks.json.
    python verify_audit.py updated.xlsx comparison.xlsx
    python check_inputs.py updated.xlsx --comparison comparison.xlsx --predecessor november.xlsx --report preliminary.xlsx --archived archive_v3.xlsx --alternate alternative.xlsx
    python history.py updated.xlsx before_rescoring.xlsx comparison.xlsx
    python verify_aggregates.py

updated.xlsx is the designated 879-record scored export after both targeted runs. before_rescoring.xlsx is the immediately preceding export with the earlier 56 profiles. comparison.xlsx is the separate outcome-selected eICU comparison file. november.xlsx, preliminary.xlsx and archive_v3.xlsx are the November scored export, its report and the archived V3 export. alternative.xlsx is the linked alternative export with different measurements. Use the original worksheet names, field order and header positions. The scripts are study-specific.

Output guide
audit_aggregate.json covers calibration, discrimination, error, timing, subgroups, decision curves and deletion bounds. The fields seven and related matches concern the updated file only. For earlier matches and exclusions in Table 5 and S10, use history.json. Its seven analyses are ordered as in Table 5. The two confidence intervals per analysis are for the observed-minus-predicted gap and AUROC. input_checks.json covers linked versions, ranges and recency. Values are probabilities unless indicated. Multiply a probability difference by 100 for percentage points. Use unrounded quantities for arithmetic.

Execution environment for record-level analyses
Python 3.12.16, NumPy 2.3.5, pandas 2.2.3, SciPy 1.17.0, scikit-learn 1.8.0, openpyxl 3.1.5. Bootstrap seeds are specified in the programs and supplementary methods. Numerical results may vary slightly across software versions.

Crosswalk for Tables 5, S7, S10 and S12
All cutoffs refer to ICU-relative entry times. "Before 360" means all five entries precede minute 360. The preliminary ranges apply to age and the five vital signs.
  675  Timing only. audit_aggregate.json before_360, history.json before_360.
  840  Ranges only. input_checks.json range_flags.retained, history.json within_ranges. Both use the same 5,000 draws with seed 6705.
  649  Both timing and ranges. input_checks.json ranges_and_before_360, seed 5012.
  610  Both criteria after excluding revised records. history.json ranges_and_before_360_excluding_56. Of the original 56, 39 survived both criteria and 17 had already been excluded. The single score-only correction is not an automatic exclusion here.
The history.json names refer to the analysis field of each entry in analyses. The current file has zero matches on the seven predictors. The membership of the 56 revised records is reconstructed from the preceding export.
Figure 3 uses the 501 points in audit_aggregate.json smooth.evaluation. These are the fitted spline values over the full observed risk range. The Wilson intervals in deciles describe the group proportions.


Regenerating figures
Run python render_figures.py to write PNG and vector PDF files under figures/. The plots use the aggregate JSON files and fixed article values, including archived US summary estimates. This is a reproduction script for this release only. It is not designed to analyse new cohorts. Figure S3 requires the original restricted score and outcome pairs. Authorized investigators may run python render_figures.py --scored updated.xlsx to include that panel. The SHA-256 digest must match. No individual scores or identifiers are supplied here.
Rendering additionally uses Matplotlib 3.10.8. The authors used ChatGPT (OpenAI) to assist with Python programming and figure preparation.
