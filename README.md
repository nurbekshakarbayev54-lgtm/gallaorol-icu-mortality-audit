# Blood pressure timing and ICU mortality risk review at six hours

Analysis for *Timing of systolic blood pressure measurements and mortality risk review six hours after intensive care admission in Uzbekistan and Kazakhstan*.

We examined how the age of the last systolic blood pressure reading changed which ICU stays qualified for review. The analysis used stored risk estimates from three hospitals. We included 1,842 adult stays with known hospital outcomes. Another 220 adults in Almaty had unknown outcomes and were excluded.

[Download the aggregate Excel workbook](ICU_Aggregate_Data.xlsx) · [Download the analysis ZIP](ICU_Aggregate_Analysis.zip) · [Read the methods and file guide](analysis/README.md)

## What changed when the time window widened?

We required estimated risk of at least 20% and four other vital signs measured within five minutes. The three numbers in each series correspond to maximum blood pressure reading ages of **5, 15 and 30 minutes**, respectively.

| Setting | Stays | Hospital deaths | Eligible for review | Fixed reviews | Deaths on fixed lists |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gallaorol, Uzbekistan (two hospitals) | 879 | 213 | 55 / 104 / 126 | 55 | 34 / 35 / 38 |
| Almaty, Kazakhstan (one hospital) | 963 | 565 | 540 / 628 / 628 | 540 | 370 / 421 / 421 |

For fixed lists, we kept each hospital’s monthly review count at the five-minute level and selected the eligible stays with the highest stored risks. The share of all hospital deaths represented on these lists changed by 1.88 percentage points in Gallaorol (95% CI −1.43 to 3.94) and 9.03 points in Almaty (6.49 to 11.25) from five to 30 minutes. The retrospective comparisons measure selection. They cannot establish whether review would change treatment or survival.

## Verify the aggregate results and reproduce the figures

From the repository root, use Python 3.12 in a fresh environment. If you downloaded the analysis ZIP, start inside the extracted directory and skip the first line.

```sh
cd analysis
python verify.py
python -m pip install -r requirements.txt
python figures.py
python monthly_plot.py
python switch_plot.py
```

The first check uses the Python standard library. The plotting scripts produce four main figures, four supplementary figures and a graphical abstract under `Figures/`. The [workbook](ICU_Aggregate_Data.xlsx) summarizes results by hospital, review capacity, month and workload limit. Its totals use the combined Gallaorol row once.

## Data access and earlier results

Only analysis code and aggregate results are shared. Individual records, signed consent forms, model weights and US clinical extracts are excluded. Independent reproduction of the original risk scores requires separate access to the original model. The scripts do not provide a tool for patient care.

The [earlier two-hospital audit](https://github.com/nurbekshakarbayev54-lgtm/gallaorol-icu-mortality-audit/tree/397f1ffffdc890f41c448c071f426e70f5946d3e) used 879 Gallaorol stays. Those stays are included in this analysis. Do not combine the two releases as independent samples.

ChatGPT assisted with statistical programming and figure preparation.
