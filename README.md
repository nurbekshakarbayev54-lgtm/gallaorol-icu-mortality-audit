# ICU mortality prediction at six hours in Gallaorol, Uzbekistan

Analysis files for *In-hospital mortality prediction at ICU hour six: a retrospective audit of calibration and vital sign recency in Gallaorol, Uzbekistan*.

The audit covers 879 stored risk scores and 213 in-hospital deaths. Observed mortality exceeded mean predicted risk by 8.16 percentage points. The three US test cohorts provide historical benchmarks. These results describe a retrospective audit and do not establish clinical utility.

## Verify the aggregate results

Run from the repository root with Python 3.12. The verification script uses the standard library only.

```sh
python verify_aggregates.py
```

Expected results include mean risk 16.07671%, observed minus predicted mortality 8.15537 percentage points and AUROC 0.74910. The checks cover arithmetic consistency, including the analyses excluding revised records. They cannot establish the accuracy of the source charts or reproduce individual predictions.

## Recreate the figures

Use a separate Python environment for the plotting dependencies.

```sh
python -m pip install -r requirements.txt
python render_figures.py
python plot_recency.py
python plot_hospitals.py
```

The plotting scripts write to `figures/`. They generate five main figures and twelve supplementary figures. Figure S3 requires individual scores and outcomes and is skipped by default.

## Files

[ICU_Aggregate_Data.xlsx](ICU_Aggregate_Data.xlsx) presents cohort estimates, risk groups, measurement recency, subgroups and sensitivity analyses. The workbook contains aggregate results only. The Python scripts read the JSON files directly.

[ICU_Aggregate_Analysis.zip](ICU_Aggregate_Analysis.zip) is the analysis archive. Its scripts, instructions and aggregate results are also available individually.

| File | Contents |
| --- | --- |
| [audit_aggregate.json](audit_aggregate.json) | Performance, calibration, timing, risk groups and decision curves |
| [history.json](history.json) | Changes across exports and analyses of the 56 revised records and 57 recalculated scores |
| [input_checks.json](input_checks.json) | Range checks, measurement recency and comparisons across exports |
| [README.txt](README.txt) | Original analysis instructions, table crosswalk, software versions and restricted reanalysis steps |
| [verify_aggregates.py](verify_aggregates.py) | Internal consistency checks using five aggregate files |
| [render_figures.py](render_figures.py) | Figure rendering from aggregate results and archived benchmarks |
| [verify_audit.py](verify_audit.py), [check_inputs.py](check_inputs.py), [history.py](history.py) | Study-specific programs for authorized reanalysis with restricted workbooks |

See `recency_audit.py` and `recency_audit.json` for the two-hospital analysis, systolic pressure age and five-minute bootstrap contrast. See `plot_recency.py` for Figure S13.

## Calibration by hospital
Collection ran from 19 May 2025 through 16 November 2026. Hospital 01 was G‘allaorol tuman markaziy shifoxonasi (310 stays). Hospital 02 was G‘allaorol tumani tibbiyot birlashmasi (569 stays).

See `hospital_analysis.json` for Tables S21 and S22. The four calibration measures use the order estimate, lower limit, upper limit. Quartiles are ordered 25th, 50th, 75th. Run `python plot_hospitals.py` to reproduce Figure 5. For a separately authorized local reanalysis see `hospital_analysis.py` and `README.txt`.

## Data access

Keep the original clinical records, linkage keys, model files and MIMIC-IV or eICU-CRD extracts outside this repository. Access to restricted data requires separate authorization. Run any record-level reanalysis in a private working directory because those scripts overwrite the aggregate outputs.

The authors used ChatGPT (OpenAI) to assist with statistical programming and figure preparation.
