# MarketPulse

**Do more complex models reliably beat simple baselines when forecasting stock index returns?**

[Manuscript (PDF)](paper/MarketPulse_Research_Paper.pdf) · [Findings](#point-forecasts) · [Method](#walk-forward-design) · [Uncertainty](#prediction-intervals) · [Reproduce](#reproduce) · [Evidence](docs/README_EVIDENCE.md)

MarketPulse compares three learned models (ordinary least squares, random
forest and a one-layer LSTM) with two simple baselines (zero return and a
fixed historical mean). The retrospective study covers the NASDAQ-100 and
S&P 500 at horizons of 1, 5 and 20 trading sessions.

Across **282 purged walk-forward folds**, all five methods used the same
**71,064** distinct index–date–horizon forecast origins, yielding
[**355,320 forecasts**](results/walkforward/full/predictions.csv.gz) in total.

Random forest had the lowest pooled error in **three of six** index–horizon
combinations. After Holm correction, the forest outperformed the LSTM in
five of the six. **None of the forest’s gains over either simple baseline
survived that correction.**

> **Manuscript** · [*MarketPulse: Retrospective Evidence on Forecast Complexity, Temporal Robustness, and Delayed Uncertainty Calibration*](paper/MarketPulse_Research_Paper.pdf)<br>
> Yug More · Unpublished research draft · No external peer review<br>
> [Read online](paper/MarketPulse_Research_Paper.md) · [Source](paper/manuscript_source.md) · [LaTeX](paper/MarketPulse_Research_Paper.tex) · [Tables](paper/tables/) · [§8.2 comparator note](docs/README_EVIDENCE.md#manuscript-comparator-note)

## Point forecasts

On the S&P 500 at one session, random forest reduced mean squared error
(MSE) by **1.31%** relative to zero return. The nominal two-sided *p* value
was **0.028**. After adjustment for 18 comparisons it was **0.311**.

<picture>
  <source media="(max-width: 700px)" srcset="docs/assets/readme/paired-skill-mobile.svg">
  <img width="820" src="docs/assets/readme/paired-skill.svg" alt="Random forest versus zero return, historical mean and LSTM at every horizon. The only adjusted differences against simple baselines favor both baselines on the S&amp;P 500 at 20 sessions. Forest beats LSTM except on the NASDAQ-100 at 20 sessions after adjustment.">
</picture>

*Figure 1. Random forest against each [comparator](paper/tables/original_primary.csv).*
Positive values favor the forest. Bars show marginal 95% moving-block bootstrap
confidence intervals for relative MSE reduction. Bold values mark Holm-adjusted
*p* < 0.05 for paired squared-loss differences. The correction applies to the
tests alone.

### Lowest pooled error by horizon

| Horizon | NASDAQ-100 | S&P 500 |
| ---: | --- | --- |
| 1 | Random forest | Random forest |
| 5 | Random forest | Historical mean |
| 20 | Zero return | Historical mean |

The [rankings](results/walkforward/full/pooled_metrics.csv) use root mean squared
error (RMSE) over all test origins on each index’s own calendar. The LSTM
ranked last in all six settings. At 20 sessions on the S&P 500, both baselines
beat the forest after correction. A nonsignificant result elsewhere does
not establish equivalence.

## Walk-forward design

A forecast origin is the close of session *t*. Given index close *C[t]*,
the target is the log change `log(C[t+h] / C[t])` over the next *h* observed
trading sessions. The [two stored histories](data/README.md) differ in length.

- **NASDAQ-100** · 6,289 sessions from 2000-01-03 to 2024-12-31 · 13 folds per horizon
- **S&P 500** · 23,323 sessions from 1927-12-30 to 2020-11-04 · 81 folds per horizon

Each expanding fold has at least 2,520 training origins, 252 validation
origins and 252 test origins. A label from an earlier block must end strictly
before the next block starts. This excludes even a label ending on the first
test date.

<picture>
  <source media="(max-width: 700px)" srcset="docs/assets/readme/walk-forward-mobile.svg">
  <img width="820" src="docs/assets/readme/walk-forward.svg" alt="First three NASDAQ-100 five-session folds. Training expands by 252 origins. In December 2011 the last validation origin is the 7th. The five excluded origins run from the 8th to the 14th. The first test forecast on the 15th targets the 22nd.">
</picture>

*Figure 2. First three [NASDAQ-100 five-session folds](results/walkforward/full/fold_plan.json).*
The slashes omit a shared training prefix. The enlarged boundary shows why
December 8 is excluded from validation. Its return ends on December 15, the
first test origin.

Test blocks advance by 252 origins. Earlier outcomes can enter later fits
once they mature. Across horizons, the forecast origins span
[23,726 distinct index–date pairs](docs/final_metrics.json). Shared training
histories and overlapping returns make these observations dependent.

### Fitting and selection

The [ten features](src/marketpulse/features.py) use closes through the origin
to compute current and lagged returns, momentum, rolling means, volatility,
distance from a moving average and relative strength (RSI). Every procedure
shares the same eligibility rule of 20 complete feature rows. The runner fits
scalers on training origins only.

- [Zero return and historical mean](src/marketpulse/models/baselines.py) predict zero or the mean of the retained training targets, fixed throughout the test block.
- [Ordinary least squares (OLS) and random forest](src/marketpulse/models/classical.py) use the latest standardized feature vector. Each forest has 200 trees, a minimum of five samples per leaf and depth 4 or 8.
- The [one-layer long short-term memory network (LSTM)](src/marketpulse/models/lstm.py) reads a 20-session sequence with 16 or 32 hidden units. It restores the best validation checkpoint within 25 epochs.

Validation RMSE selects the forest depth and LSTM size. The selected fits
stay fixed during testing as new feature rows arrive.
[Model settings](configs/benchmark.toml) · [Fold protocol](configs/forecasting.toml) · [Boundary tests](tests/test_forecasting_pipeline.py)

### Statistical comparisons

Adjacent five-session returns share four daily changes. The [inference code](src/marketpulse/evaluation/reliability.py) pairs
losses by origin, target date and outcome. It uses heteroskedasticity and autocorrelation consistent
(HAC) standard errors with Bartlett weights
through lag 19 for two-sided normal-reference tests and 2,000 moving-block
resamples of length 20 for marginal intervals. Blocks cannot cross gaps in
selected periods. Lengths 40 and 80 are sensitivity checks.

Holm correction applies separately to each family at the 5% level.

- **[18 point comparisons](paper/tables/original_primary.csv)** test random forest against zero, the mean and LSTM in all six settings. OLS enters the rankings only.
- **[30 seed comparisons](paper/tables/expanded_primary.csv)** test forest and LSTM against each baseline and against one another on selected folds.
- **[60 interval comparisons](paper/tables/adaptive_primary.csv)** test adaptive against trailing interval scores for all five procedures, six settings and two nominal levels.

## Sensitivity to dates and seeds

**Common dates.** Restricting evaluation to [2,232 shared origins and target dates](results/robustness/matched/metrics.csv)
per index and horizon changes the five-session S&P 500 leader from historical
mean to OLS. Training histories still differ.

**Repeated fits.** The main study uses seed 171. A [follow-up](docs/PHASE10_ROBUSTNESS.md)
uses five seeds on the first, quarter, middle, three-quarter and final folds
in each setting. This covers 30 selected folds and 1,260 test origins per setting. At 20 sessions on the NASDAQ-100,
the same LSTM procedure ranked first with seed 271 and last with seeds 371 and 571.

<picture>
  <source media="(max-width: 700px)" srcset="docs/assets/readme/seed-ranks-mobile.svg">
  <img width="820" src="docs/assets/readme/seed-ranks.svg" alt="Selected-fold ranks among five procedures. Forest is first at every seed for both one-session series and NASDAQ-100 at five sessions. NASDAQ-100 20-session LSTM ranks are 2, 1, 5, 4 and 5 in seed order.">
</picture>

*Figure 3. [Selected-fold RMSE ranks](results/phase10/seed_metrics.csv) by random seed.*
Rank 1 has the smallest pooled RMSE among all five procedures. Each column
reuses the same dates and deterministic forecasts within a setting.

The paired analysis averages squared losses at each origin across seeds.
Neither stochastic model showed a corrected improvement over a simple baseline
in this subset.

## Prediction intervals

A better interval score can coexist with worse coverage. To study this
trade-off, the calibrator centers intervals on each point forecast. It sets
their radius from up to 504 recent absolute errors, starting with at least
252. Only outcomes dated strictly before the current origin qualify.

The fixed trailing rule uses the nominal quantile. The designated adaptive
rule adjusts it at rate 0.01 according to past misses. The 80% and 90%
levels update separately.

The interval score adds a penalty for misses to interval width. Lower is
better. The adaptive method improved on the fixed trailing rule in
**20 of 60** adjusted score comparisons, all on the S&P 500 at one or five
sessions, across all point forecasts and both 80% and 90% levels.

<picture>
  <source media="(max-width: 700px)" srcset="docs/assets/readme/intervals-mobile.svg">
  <img width="820" src="docs/assets/readme/intervals.svg" alt="With zero-return centers, 90% adaptive intervals fall short of nominal coverage at 20 sessions on both indexes. Average score differences favor adaptation in all six settings, with adjusted evidence only at the two shorter S&amp;P 500 horizons.">
</picture>

*Figure 4. Adaptive 90% intervals around zero return, following [Table 4](paper/tables/interval_metrics.csv).*
Negative values mean undercoverage in the first panel and better scores
in the second. Bars show marginal 95% block intervals. This view holds the
forecast center and nominal level fixed.

At 20 sessions on the S&P 500, adaptation narrowed mean width from 0.1303 to
0.1295 and lowered the mean score from 0.1897 to 0.1877 in log-return units.
This score difference was inconclusive after correction.
Coverage **fell from 88.54% to 87.67%**. Across all settings, the adaptive 80%
interval extended outside its 90% counterpart in [1,494 of 347,500 eligible pairs](results/phase11/diagnostics.csv).
These experiments provide no distribution-free coverage guarantee.

[Fixed calibration](docs/FORECAST_CALIBRATION.md) · [All four adaptive variants](docs/PHASE11_ADAPTIVE_UNCERTAINTY.md) · [Coverage intervals](results/phase11/coverage_uncertainty.csv)

## Research software

<picture>
  <source media="(max-width: 700px)" srcset="docs/assets/readme/workflow-mobile.svg">
  <img width="820" src="docs/assets/readme/workflow.svg" alt="The Python runner validates stored histories, aligns features and targets, fits each fold and saves forecasts and reports. The pooled archive supplies paired loss analysis and residual-based interval calibration.">
</picture>

*Figure 5. [Walk-forward runner](src/marketpulse/experiments/walkforward.py) and [saved outputs](results/walkforward/README.md).*
The analysis scripts can reuse the pooled predictions without retraining.
Seed sensitivity adds separate stochastic fits.

- [Data checks](src/marketpulse/data/) flag duplicate or disordered dates, missing values and invalid prices. The loader preserves row order.
- [Recovery checks](src/marketpulse/experiments/recovery.py) compare input hashes, settings, fold boundaries and prediction records before reusing completed work.
- [CI](.github/workflows/ci.yml) runs tests, exercises the neural path and checks archived calculations, [claim bindings](paper/evidence/manuscript_manifest.json) and [publication assets](paper/evidence/assets_manifest.json).

## Reproduce

From the root of a full Git clone, use Bash with Python 3.11 or newer. CI
uses 3.12. The research extra includes PyTorch and Matplotlib. No API key or
market data download is needed.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e \
  ".[research,dev]"
python -m pytest
```

**Verify the archive and redraw the figures.** Check the frozen counts,
targets and hashes, then recompute the primary statistics from the archive.
The last command writes only the [README figures](docs/assets/readme/).

```bash
python -m \
  marketpulse.frozen_metrics verify
python \
  scripts/scientific_verification.py
python scripts/readme_figures.py
```

**Try a small fit.** Smoke mode runs all five procedures on the final two
one-session NASDAQ-100 folds with reduced training budgets. Its scores are
excluded from the study.

```bash
run=$(mktemp -d) &&
  marketpulse-walkforward \
    --mode smoke \
    --output "$run/smoke"
```

<details>
<summary>Audit all six saved studies and plan a full refit</summary>

The audit restores ignored fold CSVs in the checkout and writes fresh logs.
Some checks resolve historical Git objects. Use a clean clone with full history.

```bash
audit=$(mktemp -d) &&
  python \
    scripts/audit_all_research.py \
    --output "$audit/logs"
marketpulse-walkforward --help
```

For the full point study, use `--mode full` and a fresh
output path outside the archive. This retrains all folds on CPU. The seed and
interval studies have separate runners. Model weights were never archived,
and 210 recovered folds lack original execution records, so exact historical
replay remains unavailable.

[Reproduction guide](docs/REPRODUCIBILITY_GUIDE.md) · [Recovery notes](docs/RECOVERY.md) · [Figure sources](docs/README_EVIDENCE.md#figure-sources)

</details>

## Research limits

Both US index histories had already informed project decisions. The three
corrections cover only the specified comparisons. The
[historical rehearsal](docs/PHASE9_INDEPENDENT_VALIDATION.md) tested the
[prospective protocol](configs/independent_validation.json) on familiar data.
Independent forward validation remains open.

The files record price indexes. Dividend reinvestment and point-in-time
constituents are unverified. Early S&P values predate the modern index.
[Source versions and rights](data/README.md) remain incomplete. Dependence
estimates may be unreliable across regime changes, and the small model
grids limit generalization. No experiment evaluates trading costs or profits.
This is empirical research and provides no investment advice.

## Citation and contributors

For citation, use the [unpublished draft](paper/MarketPulse_Research_Paper.pdf)
by Yug More and identify the repository revision used. Final submission
authorship and consent remain open.

Yug More (`Yug-More`) contributed the NASDAQ-100 notebooks and data to the
original course project. Srihan Cheemangunta (`srihanrc`) contributed the S&P 500
notebooks and data. Both edited the README. Later commits under `Yug-More`
record the research package, audits and finalization.

[Course project audit](docs/REPOSITORY_AUDIT.md) · [Contribution boundaries](docs/FINAL_PROJECT_METRICS.md#project-and-contribution-boundaries) · [Research evidence](docs/README_EVIDENCE.md)

The repository has no project license file.
