# Madrid Deal-Sourcing Engine
### Finding mispriced homes in real time with machine learning

*AI for Finance, MiF AG-1. Final Capstone Project, Type A (free application). IE Business School, Master in Finance.*

The [Madrid Deal Finder](https://fmc-ie.github.io/madrid-deal-sourcing/) needs no login or install. It shows every home listed for sale in Madrid in March 2026, valued by the model. Tap *Targets* to set the highest price, the target return and the risk you accept, then open a home. Its sheet starts with the asking price against the model's value; *Flip* then shows the return after every cost, what to offer and the risk, and *Rent* shows the net yield and where the rent goes.

To see the analysis without running anything, open [`madrid_deal_sourcing.ipynb`](madrid_deal_sourcing.ipynb); GitHub shows every chart and table already computed.

To re-run everything, open it in Colab [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/fmc-ie/madrid-deal-sourcing/blob/main/madrid_deal_sourcing.ipynb) and choose *Runtime*, *Run all*. The notebook downloads its data from this repository, installs the only package Colab lacks (Optuna) and rebuilds every number, table and figure in about 20 minutes on the free CPU runtime.

---

## The problem

About 342 homes are listed for sale in the city of Madrid every day. A small investor, whether a *flipper* who buys, renovates and resells or a *buy-to-let* landlord, can visit only a handful a week, and good deals disappear in days. This project builds the engine that tells the investor which new listings deserve a phone call. As each listing appears, a gradient-boosted automated valuation model (AVM) estimates what the home is worth, what it would be worth renovated and what it would rent for, using only information available at that moment. The engine then turns those estimates into net returns after all Spanish transaction costs (6 % transfer tax, notary, renovation, holding and selling costs), with a calibrated downside. The evaluation is a strict walk-forward test on 81,000 real listings published between September 2025 and March 2026.

## Results (out-of-time test months, December 2025 to March 2026)

### 1. Valuation accuracy

Each model is re-trained every month on the past only. Lower MdAPE is better; PPE10 is the share of homes valued within ±10 %.

| Model | Sale MdAPE | Sale PPE10 | Rent MdAPE | Rent PPE10 |
|---|---|---|---|---|
| Naive comparables (neighbourhood €/m² × size) | 14.2% | 37% | 16.4% | 32% |
| Hedonic OLS (neighbourhood fixed effects) | 11.9% | 44% | 11.9% | 43% |
| Random forest | 10.3% | 49% | 10.0% | 50% |
| LightGBM (no text) | 10.1% | 49% | 10.5% | 48% |
| **LightGBM + text (final)** | **10.0%** | **50%** | **9.8%** | **51%** |

* The final model beats every benchmark, with Diebold–Mariano statistics between -4.4 and -48.1 for sale (all p < 0.001), and it beats naive comparables and OLS in every month.
* Asking prices rose 5.5% in six months (hedonic index). Deflating the target and forecasting the index with a random walk with drift removes the systematic under-valuation of new listings: the median bias moves from -1.9% to +0.2%.
* Conformal 80 % prediction intervals cover 79.5% of sale prices and 79.8% of rents out of time (pooled Kupiec p = 0.10 and 0.42; per-month tests in the notebook).

### 2. Realised market behaviour

Homes that the model flags as expensive later cut their asking price, and homes it flags as cheap do not.

* For rentals, the information coefficient of the mispricing signal against the later price revision is -0.214 for LightGBM, against -0.152 for OLS and -0.068 for naive comparables.
* For sales, all three signals are similarly informative (IC between -0.14 and -0.15).
* A rent model applied to homes advertised for both sale and rent predicts the rent actually asked with an MdAPE of 12.3% (n = 147).

### 3. Walk-forward deal-sourcing backtest

Top 20 deals per month, after all costs, marked to market by independent appraisals estimated only on later listings.

| Flip strategy (9-month ROI, net) | Expected when buying (ex ante) | Realised (consensus appraisal) | Hit rate | Worst case across appraisal methods |
|---|---|---|---|---|
| Random selection | – | -14.8% | – | -16.7% |
| Naive comparables | 36.9% | 15.6% | 88% | 5.6% |
| Hedonic OLS | 27.2% | 18.3% | 91% | 10.4% |
| **LightGBM + text** | 17.6% | 16.2% | 85% | 13.7% |

Screening turns a loss from random selection into a double-digit net return, and this holds under every cost assumption and appraisal method. The realised returns of the model-based screeners are statistically indistinguishable from one another. The machine-learning model differs in that its expected returns come true. Naive comparables overstate the return by 21.3 pp, which would make an investor overbid. The model also has the best worst case across appraisal methods. Sections 13 and 15 of the notebook discuss these limits.

## Reproducing the results

| Where | How |
|---|---|
| Google Colab (recommended) | Click the badge, then *Runtime*, *Run all*. No keys and no manual steps. |
| Local | `pip install -r requirements.txt`, then `jupyter lab madrid_deal_sourcing.ipynb` and run all cells. The notebook finds `data/` locally. |
| Quick check | Set the environment variable `CAPSTONE_FAST=1` (skips Optuna and the random forest, ~4 min). Numbers then differ slightly from the manuscript. |

* All randomness is seeded (`SEED = 42`) and LightGBM runs in deterministic mode, so a re-run on the same platform gives identical numbers.
* On another platform the numbers move slightly: LightGBM's floating-point arithmetic differs, so Optuna picks other hyper-parameters. A Colab run (Linux, Python 3.13) gave a sale MdAPE of 9.8% (10.0% here) and a realised flip return of 15.6% for the model's picks (16.2% here); every conclusion holds (manuscript, Annex A).
* The data file is verified by its SHA-256 (`ff85c6962501f67e…`).
* Every headline number is exported to `outputs/results.json` and `outputs/results.md`, every figure to `outputs/figures/` and every table to `outputs/tables/`.
* Library versions are printed by the first cell and stored in `results.json`.
* The committed outputs were produced in 14.9 minutes on a laptop (2 CPU threads) with the library versions in `requirements.txt`; Colab's free runtime takes about 20 minutes.

## Repository structure

```
madrid-deal-sourcing/
├── madrid_deal_sourcing.ipynb   # the complete, self-contained analysis (single source of truth)
├── data/
│   ├── madrid_listings.parquet  # 81,776 anonymised listings (Madrid city, Sep 2025 – Mar 2026), 23 MB
│   └── README.md                # data dictionary, provenance and terms of use
├── outputs/
│   ├── figures/                 # every figure of the manuscript (PNG, 200 dpi)
│   ├── tables/                  # every table (CSV)
│   ├── results.json / results.md# every headline number quoted in the manuscript
│   └── deal_finder.html         # the product: mobile-friendly investor simulator of the March 2026 listings (open in a browser)
├── docs/index.html              # the same page, published with GitHub Pages
├── scripts/build_dataset.py     # how the anonymised dataset was built from the raw snapshots (provenance only)
└── requirements.txt
```

## Methodology at a glance

| Financial-data challenge | How it is handled |
|---|---|
| Look-ahead bias | Monthly expanding-window walk-forward. Every estimated object (neighbourhood medians, price index, TF-IDF vocabulary, models, conformal calibration) is re-fitted on past data only. Cleaning uses fixed thresholds, never full-sample quantiles. |
| Leakage through duplicates | Re-advertisements of the same home are linked by union–find on location, size and description. Only first appearances are modelled, so no test home was ever seen in training. |
| Target leakage | No €/m² inputs. Digits are removed from the text. The text score is stacked out-of-fold. |
| Hyper-parameter snooping | Optuna (TPE) tunes on the Oct–Nov 2025 development folds only. The Dec–Mar test folds are scored once. |
| Non-stationarity | Hedonic monthly price index, with a deflated target and a random-walk-with-drift index forecast. |
| Missing data | Native missing-value handling in the trees. Median imputation with missing indicators in OLS. Domain rules where the API omits a field. |
| False bargains | Keyword flags for bare ownership, occupied homes, auctions and bidding sales, partial ownership, price-capped social housing, commercial premises and sitting tenants. An Isolation Forest and a "too cheap" rule send implausible listings to a human-review queue. |
| Uncertainty | Conformalised quantile regression, back-tested with the Kupiec proportion-of-failures test. |
| Interpretability | Grouped permutation importance on held-out data; TreeSHAP turned into a euro bridge for each alert ("+€X for the location…"); the counterfactual renovation premium by district; a maximum and a safe offer price for every flip. |
| Economic evaluation | Transaction costs, cost and capacity sensitivity, robustness across months and across three independent appraisal methods (including the ECO/805/2003 comparison method). |

## Manuscript and notebook map

Every figure and table is written by exactly one notebook section (`outputs/figures/`, `outputs/tables/`).

| Manuscript section | Output | Notebook section |
|---|---|---|
| 1. Introduction & business problem | success metrics and bars (notebook introduction); cost assumptions | 0–1 |
| 2. Data & methodology | tables 01–05 (listings per month, missing values, cleaning log, duplicates, keyword flags) | 2–3 |
| | `fig01_hedonic_price_index`, table 06 | 4 |
| | `fig02_walk_forward_design` | 4 |
| | table 07 (tuned hyper-parameters) | 6 |
| 3. Empirical results | `fig03_accuracy_ladder`, `fig04_accuracy_by_month`, tables 08–13 (accuracy, Diebold–Mariano, error analysis, largest errors) | 8 |
| | table 14 (interval coverage, Kupiec) | 9 |
| | `fig05_permutation_importance`, `fig06_renovation_premium_by_district`, tables 15 and 17 | 10 |
| | `fig07_realised_revisions_by_quintile`, tables 18–20 | 11 |
| | table 21 (rent model on homes listed for sale and rent) | 12 |
| | `fig08_backtest_expected_vs_realised`, `fig09_backtest_appraiser_matrix`, tables 22–27 (backtest, appraisal methods, sensitivity, cohorts) | 13 |
| | `fig10_engine_pipeline`, `fig11_one_alert_end_to_end`, tables 28–29, `deal_finder.html` | 14 |
| 4. Conclusion & implementation risks | table 30 (investor scorecard: every objective against its result) | 15 |

## Limitations (see the notebook for the full discussion)

* The prices are asking prices, not transaction prices. The negotiation haircut and the ex-post appraisals approximate transaction values, but they do not observe them.
* The backtest is mark-to-model by necessity. The appraisal-method matrix shows the "home bias" this creates, and only conclusions that survive every appraisal method are claimed.
* The sample covers seven months of a single, rising market, the city of Madrid only, and one portal.
* The false-bargain rules were refined after inspecting surfaced deals. Their prevalence is similar in the development and test periods.
* Deployment faces legal limits.
  * Portal terms of service and personal data in free text (GDPR).
  * In Spain, valuations for mortgage purposes require a certified appraiser (Orden ECO/805/2003). An AVM can screen deals, but it cannot replace that appraisal.
  * Housing-law changes (Ley 12/2023, rent caps in stressed areas) would alter buy-to-let economics.

## References

* Romano, Y., Patterson, E. and Candès, E. (2019). Conformalized quantile regression. *NeurIPS*.
* Rosen, S. (1974). Hedonic prices and implicit markets. *Journal of Political Economy*, 82(1).
* Ke, G. et al. (2017). LightGBM: a highly efficient gradient boosting decision tree. *NeurIPS*.
* Breiman, L. (2001). Random forests. *Machine Learning*, 45.
* Lundberg, S. and Lee, S.-I. (2017). A unified approach to interpreting model predictions. *NeurIPS*.
* Liu, F. T., Ting, K. M. and Zhou, Z.-H. (2008). Isolation forest. *ICDM*.
* Diebold, F. X. and Mariano, R. S. (1995). Comparing predictive accuracy. *Journal of Business & Economic Statistics*, 13(3).
* Kupiec, P. (1995). Techniques for verifying the accuracy of risk measurement models. *Journal of Derivatives*, 3(2).
* Akiba, T. et al. (2019). Optuna: a next-generation hyperparameter optimization framework. *KDD*.
* Gu, S., Kelly, B. and Xiu, D. (2020). Empirical asset pricing via machine learning. *Review of Financial Studies*, 33(5).
* Orden ECO/805/2003, de 27 de marzo, sobre normas de valoración de bienes inmuebles (BOE).
