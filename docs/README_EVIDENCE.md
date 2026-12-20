# MarketPulse evidence guide

[README](../README.md) · [Manuscript](../paper/MarketPulse_Research_Paper.md) · [Study results](FINAL_RESEARCH_RESULTS.md) · [Reproduction guide](REPRODUCIBILITY_GUIDE.md)

[Workflow](#research-workflow) · [Seed ranks](#seed-sensitivity) · [Additional checks](#running-additional-checks) · [Figure sources](#figure-sources)

The README reports **archived retrospective experiments**. The computational
checks below reconstruct quantities from saved forecasts. They do not recreate
the original training runs or supply new market observations. The small smoke
run contributes no results.

## Manuscript comparator note

In §8.2, the paragraph following Table 2 attributes the S&P 500, 20-session
estimate of 6.5653 × 10⁻⁵ to the zero-return comparator. The
[template](../paper/manuscript_source.md) uses the words “versus zero” with
the `RF_SP20` placeholders. The [renderer](../src/marketpulse/publication.py)
binds those placeholders to `historical_mean`. This affects prose in the
[Markdown](../paper/MarketPulse_Research_Paper.md), [TeX](../paper/MarketPulse_Research_Paper.tex)
and [PDF](../paper/MarketPulse_Research_Paper.pdf) (page 8).

[Table 2 data](../paper/tables/original_primary.csv) and the [original comparisons](../results/statistical_reliability/comparisons.csv)
agree on both rows. Differences below are forest MSE minus baseline MSE in
squared log returns, scaled by 100,000 for readability.

| Forest vs. | Zero return | Historical mean |
| --- | ---: | ---: |
| Difference | +4.7485 | +6.5653 |
| Marginal 95% interval | [1.7439, 8.2564] | [3.6398, 9.9993] |
| Nominal *p* | 0.003706 | 0.00005892 |
| Holm *p* | 0.044467 | 0.000943 |

Both adjusted tests indicate higher forest loss. Figure 2 in the README uses
relative reduction, so the same two effects appear to the **left** of zero.
The draft and evidence remain unchanged. A future manuscript revision should
name both comparators explicitly, bind each estimate to its label and verify
the rendered sentences against their table rows before rebuilding the paper.

## Research workflow

<picture>
  <source media="(max-width: 700px)" srcset="assets/readme/workflow-mobile.svg">
  <img width="820" src="assets/readme/workflow.svg" alt="The Python runner validates stored histories, aligns features and targets, fits each fold and saves forecasts and reports. The pooled archive supplies paired loss analysis and residual-based interval calibration.">
</picture>

*The [walk-forward runner](../src/marketpulse/experiments/walkforward.py) saves [pooled forecasts](../results/walkforward/README.md) for reuse.*
The point comparison and interval analyses read the same archive. Seed
sensitivity requires additional fits. [Continuous integration](../.github/workflows/ci.yml)
exercises the neural path, checks [claim bindings](../paper/evidence/manuscript_manifest.json)
and verifies the [publication assets](../paper/evidence/assets_manifest.json).

## Forecasts and samples

**Inputs and targets (§§4–5).** The [catalog](../configs/datasets.toml) records
the two CSV schemas and acquisition gaps. The [stored histories](../data/README.md)
cover 6,289 NASDAQ-100 sessions (2000-01-03 to 2024-12-31) and 23,323 S&P 500
sessions (1927-12-30 to 2020-11-04). [Ingestion](../src/marketpulse/data/)
preserves observed dates. These are price indexes. Dividend reinvestment and
point-in-time constituents are unverified. Early S&P observations predate
the modern index.

The [target](../src/marketpulse/targets.py) reads the
close *h* rows ahead to compute `log(C[t+h] / C[t])`. [Features](../src/marketpulse/features.py) include daily
log returns at lags 0, 1 and 5, momentum and mean returns over 5 and 20 sessions,
20-session volatility and log distance from the moving average, and 14-session
RSI. Volume is excluded. [Sequence windows](../src/marketpulse/sequences.py)
end at the origin. [Tests](../tests/test_forecasting_pipeline.py) perturb future
prices and check feature prefixes, standardization and label boundaries.

**Fitting (§§5–6).** [Partitioning](../src/marketpulse/evaluation/partitions.py)
anchors the last test at the final eligible origin, steps back by 252 and
returns folds in chronological order. The [protocol](../configs/forecasting.toml)
and [model grid](../configs/benchmark.toml) feed
[`score_split`](../src/marketpulse/experiments/benchmark.py).
[Baselines](../src/marketpulse/models/baselines.py) share the test dates with
[OLS and forest](../src/marketpulse/models/classical.py) and the [LSTM](../src/marketpulse/models/lstm.py).
All procedures require 20 complete feature rows. The historical mean stays
fixed at the mean of the retained training targets. OLS and the forest take
the latest scaled vector. The forest uses 200 trees with a minimum of five
samples per leaf. The one-layer LSTM reads a 20-session sequence. Validation
RMSE selects depth 4 or 8 and hidden size 16 or 32, respectively. The LSTM
restores the best validation checkpoint within 25 epochs.
Ties favor smaller depth or hidden size. The LSTM uses Adam at 0.001, batches
of 256 and patience 5. The selected fits stay fixed during testing. There
is no refit on combined training and validation data.

**Denominators (§6).** In the [compressed forecasts](../results/walkforward/full/predictions.csv.gz),
one row identifies an index, horizon, fold, date and procedure. The
[freeze verifier](../src/marketpulse/frozen_metrics.py) reconstructs target
dates and labels from the stored closes. [Frozen counts](final_metrics.json)
include the exact first and last **test origins** separately for every horizon.

- **NASDAQ-100 per horizon** — 13 folds, 3,276 origins and 16,380 forecasts.
- **S&P 500 per horizon** — 81 folds, 20,412 origins and 102,060 forecasts.
- **Both indexes across three horizons** — 282 folds, 71,064 origins and 355,320 forecasts.

Collapsing horizons leaves 23,726 index–date pairs. Collapsing indexes as well
leaves 21,475 distinct calendar dates. No count estimates independent trials.
The [recovery report](../results/walkforward/full/verification.json) identifies
210 legacy folds with missing execution context. [Recovery checks](../src/marketpulse/experiments/recovery.py)
can verify alignment and budgets without authenticating those original runs.

## Statistical evidence

Holm adjustment applies at 5% within each of three declared families.

- [18 point tests](../paper/tables/original_primary.csv) pair the forest with zero, the historical mean and LSTM in six settings.
- [30 selected-fold tests](../paper/tables/expanded_primary.csv) pair forest and LSTM with each baseline and with one another.
- [60 interval tests](../paper/tables/adaptive_primary.csv) pair adaptive and trailing scores across five centers, six settings and two nominal levels.

**Point forecasts (§§7–8, Tables 1–2).** [Pooled metrics](../results/walkforward/full/pooled_metrics.csv)
concatenate test errors before taking the square root of MSE. [Full comparisons](../results/statistical_reliability/comparisons.csv)
include secondary populations and losses. [The primary filter](../src/marketpulse/experiments/statistics_experiment.py)
keeps native squared errors at block length 20. For S&P 500 at one session
versus zero, skill is 0.01305779, nominal *p* is 0.028274 and adjusted *p* is
0.311017. Of the 18 tests, five favor the forest over LSTM, two favor a baseline
over the forest and eleven do not reject at 5%. OLS has no primary point contrast.

Using each index’s own calendar, the following procedures had the lowest
pooled RMSE in [Table 1](../paper/tables/native_metrics.csv).

| Horizon | NASDAQ-100 | S&P 500 |
| ---: | --- | --- |
| 1 | Random forest | Random forest |
| 5 | Random forest | Historical mean |
| 20 | Zero return | Historical mean |

**Inference (§7).** Adjacent five-session returns share four daily changes.
The tests match forecasts by origin, target date and outcome. [Paired loss calculations](../src/marketpulse/evaluation/reliability.py)
apply Bartlett weights 1 − *k*/20 at lags *k* = 1 through 19. The approximate
two-sided normal tests use the mean loss differential divided by its
heteroskedasticity and autocorrelation consistent (HAC) standard error.
Separate 95% percentile intervals use 2,000 moving-block draws with length
20. Blocks cannot cross gaps in selected periods. The
final block is shortened to retain sample size. Holm adjusts test
*p* values separately for the three declared families. The 40- and 80-session
checks and [regime slices](../results/statistical_reliability/regime_comparisons.csv)
are exploratory. [Methodological limits](STATISTICAL_RELIABILITY.md) include
nonstationarity, small model grids and previous exposure to the same histories.

## Seed sensitivity

**Dates and seeds (§9, Table 3).** [Endpoint matching](../src/marketpulse/experiments/robustness_data.py)
requires the same origin and actual endpoint on both indexes. Filter
[population metrics](../results/robustness/matched/metrics.csv) to
`endpoint_matched`. The five-session S&P 500 RMSE leader changes from the
training mean to OLS. This full-history restriction is distinct from the
[seed study calendars](../results/phase10/common_calendar_counts.csv), which
have no common endpoints across indexes.

The main study used seed 171. The five-seed comparison covers 30 selected
folds in total, with 1,260 test origins per index and horizon.

<picture>
  <source media="(max-width: 700px)" srcset="assets/readme/seed-ranks-mobile.svg">
  <img width="820" src="assets/readme/seed-ranks.svg" alt="Selected-fold ranks among five procedures. Forest is first at every seed for both one-session series and NASDAQ-100 at five sessions. NASDAQ-100 20-session LSTM ranks are 2, 1, 5, 4 and 5 in seed order.">
</picture>

*[Pooled RMSE ranks on selected folds](../results/phase10/seed_metrics.csv).*
Rank 1 has the smallest error among five procedures. The test dates, OLS
forecasts and baseline forecasts stay fixed across seeds. On the NASDAQ-100 at 20 sessions,
the LSTM ranked first at seed 271 and last at seeds 371 and 571.

The [initial study](../configs/robustness.toml) sampled first, middle and last
folds. The [expansion](../configs/phase10.json) added quarter positions with
the same budgets. [Seed analysis](../src/marketpulse/experiments/expanded_analysis.py)
averages five losses per origin before comparison. Of the [30 primary tests](../paper/tables/expanded_primary.csv),
three reject at 5%, all for NASDAQ-100 at one session. LSTM has higher loss
than both baselines and the forest. None supports a forest or LSTM gain over
a baseline. Selected fits reuse the same outcomes.

## Interval calibration

**Intervals (§10, Tables 4–5).** [Fixed calibration](../src/marketpulse/evaluation/calibration.py)
and [adaptive calibration](../src/marketpulse/evaluation/adaptive_calibration.py)
require prior target dates strictly earlier than the new origin. The
[designated variant](../configs/phase11.json) uses up to 504 mature absolute
residuals and updates each miscoverage level separately at rate 0.01, clipped
to [0.02, 0.5]. Warmup errors enter the history without fictitious miss feedback.
The score adds twice the distance outside the interval divided by nominal
miscoverage to its width. Hits include both endpoints.

The [60 primary comparisons](../paper/tables/adaptive_primary.csv) pair adaptive
and trailing scores at 80% and 90% on identical eligible origins. All 20
adjusted reductions occur at S&P 500 horizons 1 and 5. For the README example
filter [all methods](../results/phase11/all_methods_metrics.csv) to S&P 500,
20 sessions, `overall`, `zero_return`, 0.90 and 20,140 eligible origins.

| Measure | Trailing | Adaptive |
| --- | ---: | ---: |
| Coverage | 88.54% | 87.67% |
| Mean width | 0.1303 | 0.1295 |
| Mean score | 0.1897 | 0.1877 |

The adaptive score difference in this example has Holm *p* = 1. For
context, the volatility-scaled rule achieved 89.45% coverage, mean width
0.1493 and mean score 0.1926. Width and score are in log-return units.

[Nesting checks](../scripts/phase11_diagnostics.py)
count either 80% bound outside its 90% counterpart. Summing
[diagnostics](../results/phase11/diagnostics.csv) for `aci_w504_g001` yields
1,494 violations in 347,500 eligible procedure–origin pairs.

[Four adaptive variants](PHASE11_ADAPTIVE_UNCERTAINTY.md) · [Coverage intervals](../results/phase11/coverage_uncertainty.csv)

## Running additional checks

After [setup](../README.md#reproduce), recompute the primary statistics from
the archive. The separate smoke fit exercises all five procedures on the
last two one-session NASDAQ-100 folds with reduced training budgets.

```bash
python \
scripts/scientific_verification.py
run=$(mktemp -d) &&
  marketpulse-walkforward \
    --mode smoke \
    --output "$run/smoke"
```

### Archived studies and refitting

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

[Reproduction guide](REPRODUCIBILITY_GUIDE.md) · [Recovery notes](RECOVERY.md)

## Figure sources

Run [the generator](../scripts/readme_figures.py) from the repository root
with the [README environment](../README.md#reproduce). It uses existing
Matplotlib and pandas dependencies. To inspect an alternate build without
changing the checked-in artwork, run the following in Bash.

```bash
out=$(mktemp -d) &&
  python \
    scripts/readme_figures.py \
    --output "$out"
```

Each [SVG pair](assets/readme/) has a wide layout and a narrow layout
(`-mobile`, up to 700 CSS pixels). The same data and scales drive both. Embedded
color rules respond to the viewer’s color scheme. Matplotlib versions can
affect SVG serialization.

1. **`walk-forward`** illustrates [the first three five-session NASDAQ-100 folds](../results/walkforward/full/fold_plan.json)
   using [observed sessions](../data/nasdaq100.csv). The upper scale starts at
   the final 252 training origins of the first fold. The detail magnifies
   December 7–22, 2011. Fold numbers start at one in the illustration and
   zero in the archive.
2. **`paired-skill`** reads all 18 primary rows from [comparisons](../results/statistical_reliability/comparisons.csv).
   Plot 100 × (1 − forest MSE / comparator MSE) and 100 × the saved
   `skill_ci_lower` and `skill_ci_upper`. The numeric column is `holm_p_value`
   for the paired loss test. The paper’s forest plot instead shows absolute
   differences for the twelve simple-baseline contrasts.
3. **`intervals`** reads [coverage](../results/phase11/coverage_uncertainty.csv)
   and [score differences](../results/phase11/score_comparisons.csv) for
   `aci_w504_g001`, zero return and 90% nominal coverage. Transform coverage
   and both endpoints by 100 × (value − 0.90). Multiply primary score differences
   and endpoints by 1,000. [The study](../src/marketpulse/experiments/adaptive_study.py)
   computes both sets of marginal bounds using length 20.
4. **`seed-ranks`** checks [all 150 rows](../results/phase10/seed_metrics.csv)
   against within-index, horizon and seed RMSE ranks. The display shows
   the two stochastic procedures, with 1 indicating the lowest error.
5. **`workflow`** diagrams [planning, fitting and aggregation](../src/marketpulse/experiments/walkforward.py),
   [archive packaging](../scripts/package_walkforward.py) and the downstream
   [paired](../src/marketpulse/experiments/statistics_experiment.py) and
   [interval](../src/marketpulse/experiments/adaptive_study.py) analyses.
   The latter also uses [fixed interval records](../results/calibration/).
   The diagram omits additional seed fits and manuscript assembly.

## Verification boundaries

- [Separate arithmetic](../src/marketpulse/scientific_review.py) checks labels,
  paired results and interval summaries. The [suite of six audits](../scripts/audit_all_research.py)
  additionally checks saved studies and the historical rehearsal. These checks
  use repository evidence throughout.
- [The provenance audit](FINAL_EVIDENCE_AUTHENTICITY_AUDIT.md) records the NASDAQ
  download endpoint discrepancy, missing S&P source identifier and unresolved
  first S&P date. [Prospective intake](PROSPECTIVE_INTAKE.md) has no independent
  outcomes here. See §§11–13 for the limits on forecasting and economic claims.
- [Original course contributions](REPOSITORY_AUDIT.md) and [later research work](FINAL_PROJECT_METRICS.md#project-and-contribution-boundaries)
  follow Git history. The draft’s acknowledgments distinguish project credit
  from consent for submission. The [manuscript manifest](../paper/evidence/manuscript_manifest.json)
  checks bindings and file identity. The comparator note illustrates why
  sentence-level review is still necessary.
