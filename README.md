# MarketPulse

**Do more complex models reliably beat simple baselines when forecasting stock index returns?**

**355,320** saved forecasts · **282** purged walk-forward folds · **5**&nbsp;procedures · **3**&nbsp;horizons

> **No gain over a simple baseline survived Holm correction** in the
> [declared point-forecast tests](docs/README_EVIDENCE.md#statistical-evidence)
> across the full study and five-seed follow-up. In the full study,
> adjusted tests favored random forest over the LSTM in five of six settings.

MarketPulse compares three learned models (ordinary least squares, random
forest and a one-layer LSTM) with two simple baselines (zero return and a
fixed historical mean). The retrospective study covers the NASDAQ-100 and
S&P 500 at horizons of **1, 5 and 20 trading sessions**.

[Manuscript (PDF)](paper/MarketPulse_Research_Paper.pdf) · [Reproduce](#reproduce) · [Results](#point-forecasts) · [Uncertainty](#robustness-and-uncertainty) · [Evidence](docs/README_EVIDENCE.md)

## Research software

- **Preventing leakage.** The [walk-forward runner](src/marketpulse/experiments/walkforward.py) purges overlapping labels by horizon, builds [features](src/marketpulse/features.py) from prices available at forecast time and fits scalers on training data alone.
- **Handling delayed outcomes.** The [calibrator](src/marketpulse/evaluation/adaptive_calibration.py) updates intervals only after returns become observable.
- **Testing differences.** [Paired loss tests](src/marketpulse/evaluation/reliability.py) account for serial dependence and correct for multiple comparisons.
- **Verifying results.** Reviewers can [recompute statistics](src/marketpulse/scientific_review.py) from saved forecasts without retraining. [Recovery checks](src/marketpulse/experiments/recovery.py) verify input hashes, fold boundaries and settings.

[Workflow diagram](docs/README_EVIDENCE.md#research-workflow) · [114 tests passed](https://github.com/Yug-More/MarketPulse/actions/runs/50582116244/job/156077354447) in the full PyTorch environment on PR #19.

## Walk-forward design

At each session close, the target is the log return over the next *h*
sessions, `log(C[t+h] / C[t])`. All five procedures share [71,064 distinct
index–date–horizon origins](docs/final_metrics.json). Overlapping returns
and shared training histories make these observations dependent.

Each fold starts with at least 2,520 training origins, followed by 252 for
validation and 252 for testing. Purging removes any earlier example whose
outcome falls on or after the next block’s first date.

<picture>
  <source media="(max-width: 700px)" srcset="docs/assets/readme/walk-forward-mobile.svg">
  <img width="820" src="docs/assets/readme/walk-forward.svg" alt="First three NASDAQ-100 five-session folds. Training expands by 252 origins. In December 2011 the last validation origin is the 7th. The five excluded origins run from the 8th to the 14th. The first test forecast on the 15th targets the 22nd.">
</picture>

*Figure 1. First three [NASDAQ-100 five-session folds](results/walkforward/full/fold_plan.json).*
The slashes omit a shared training prefix. December 8 is excluded from
validation because its return ends on December 15, the first test date.

## Point forecasts

Random forest had the lowest [pooled root mean squared error](results/walkforward/full/pooled_metrics.csv)
in three of six index–horizon combinations. The LSTM ranked last in all six.
The primary point-forecast tests excluded ordinary least squares (OLS).

On the S&P 500 at one session, random forest reduced mean squared error
(MSE) by **1.31%** relative to zero return. The two-sided *p* value rose
from **0.028 to 0.311** after adjustment for 18 comparisons. At 20 sessions
on the same index, **both baselines beat the forest** after adjustment.

<picture>
  <source media="(max-width: 700px)" srcset="docs/assets/readme/paired-skill-mobile.svg">
  <img width="820" src="docs/assets/readme/paired-skill.svg" alt="Random forest versus zero return, historical mean and LSTM at every horizon. The only adjusted differences against simple baselines favor both baselines on the S&amp;P 500 at 20 sessions. Forest beats LSTM except on the NASDAQ-100 at 20 sessions after adjustment.">
</picture>

*Figure 2. Random forest against [three comparators](paper/tables/original_primary.csv).*
Positive values indicate a reduction in MSE for the forest. Bars show
marginal 95% moving-block bootstrap confidence intervals. Bold values mark Holm-adjusted *p* < 0.05 for paired
squared-loss tests. Only the tests receive the correction.

A nonsignificant result does not establish equivalence.
The [note on manuscript §8.2](docs/README_EVIDENCE.md#manuscript-comparator-note)
explains where the draft attributes the S&P 500 20-session historical-mean
estimate to the zero-return baseline.

## Robustness and uncertainty

**Rankings depend on the sample.** Restricting evaluation to [shared origin
and target dates](results/robustness/matched/metrics.csv) changed the five-session
S&P 500 leader from the historical mean to OLS. The follow-up covered 30
selected folds across all settings. For the NASDAQ-100 at 20 sessions, the
LSTM ranked first with one seed and last with two others.
[See the five-seed rankings.](docs/README_EVIDENCE.md#seed-sensitivity)

**Better scores can accompany worse coverage.** The interval score rewards
narrow intervals and penalizes misses. Adaptive calibration improved on the
fixed trailing rule in [20 of 60 adjusted score comparisons](paper/tables/adaptive_primary.csv),
all on the S&P 500 at one or five sessions.

<picture>
  <source media="(max-width: 700px)" srcset="docs/assets/readme/intervals-mobile.svg">
  <img width="820" src="docs/assets/readme/intervals.svg" alt="With zero-return centers, 90% adaptive intervals fall short of nominal coverage at 20 sessions on both indexes. Average score differences favor adaptation in all six settings, with adjusted evidence only at the two shorter S&amp;P 500 horizons.">
</picture>

*Figure 3. [Adaptive 90% intervals](paper/tables/interval_metrics.csv) around zero return.*
Negative values indicate undercoverage in the first panel and a better
adaptive score in the second. Bars show marginal 95% block intervals.

For these 90% intervals on the S&P 500 at 20 sessions, the mean score fell
from 0.1897 to 0.1877.
That difference was inconclusive after correction. Coverage **fell from
88.54% to 87.67%**. Across settings, adaptive 80% intervals extended outside
their 90% counterparts in [1,494 of 347,500 eligible pairs](results/phase11/diagnostics.csv).

## Reproduce

Use Bash and Python 3.11 or newer from the root of a full Git clone.
The research dependencies include PyTorch and Matplotlib. The saved
study requires no new market data.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e \
  ".[research,dev]"
python -m pytest
```

Check archived counts, targets and evidence hashes without refitting.

```bash
python -m \
  marketpulse.frozen_metrics \
  verify
```

[Reproducibility guide and troubleshooting](docs/REPRODUCIBILITY_GUIDE.md) · [Smoke fit, audits and refitting](docs/README_EVIDENCE.md#running-additional-checks) · [Regenerate figures](docs/README_EVIDENCE.md#figure-sources)

## Research limits

Both [index histories](data/README.md) informed development. Source records
are incomplete and redistribution rights remain unresolved. The [historical rehearsal](docs/PHASE9_INDEPENDENT_VALIDATION.md)
used familiar data. Independent prospective validation remains open.

Unsaved weights and [missing execution records for 210 folds](docs/RECOVERY.md)
prevent exact historical replay. The study provides no distribution-free
coverage guarantee and evaluates neither trading costs nor profitability.
This research provides no investment advice.

## Citation and contributors

[*MarketPulse: Retrospective Evidence on Forecast Complexity, Temporal Robustness, and Delayed Uncertainty Calibration*](paper/MarketPulse_Research_Paper.md)
by Yug More is an unpublished draft without external peer review. Cite the
repository revision used. Final submission authorship and consent remain open.

Yug More (`Yug-More`) contributed the NASDAQ-100 notebooks and data to the
original course project. Srihan Cheemangunta (`srihanrc`) contributed the S&P 500
notebooks and data. Both edited the README. Later commits under `Yug-More`
record the research package, audits and finalization.

[Course project audit](docs/REPOSITORY_AUDIT.md) · [Contribution boundaries](docs/FINAL_PROJECT_METRICS.md#project-and-contribution-boundaries) · [Research evidence](docs/README_EVIDENCE.md)

The repository has no project license file.
