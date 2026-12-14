# Clean Cooking Fiscal Incentives Simulator — Uganda, v12

## Run locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

Deploy to Streamlit Community Cloud by committing `app.py`, `model.py`, and `requirements.txt` to your repository, and choosing `app.py` as the entry point.

## New in v12

- Renamed the imported stove/component input to **Imported stoves/part costs - CIF value (UGX/stove)** in the app (stored in USD internally, as before).
- Replaced the absolute shipping and distribution cost with **Shipping and distribution (% of landed cost)**, editable independently by technology and stage. Landed cost = CIF + customs duty + infrastructure levy + import declaration fee, excluding recoverable import VAT and advance withholding. Shipping is calculated separately under each tax profile, including baseline and duty sensitivity cases. The results table shows net landed cost and calculated shipping per stove.
- Converted the former shipping defaults into percentages using default early/mid-stage net landed cost (110% of CIF), rounded to two decimals; these preserve approximately the previous shipping costs under those tax assumptions. Removed the other expenses input and its cost contribution entirely, without reallocating it to another cost. Default retail prices and fiscal amounts therefore change.

## Retained from v11

- Combined direct and other workers into one Total workers (per firm) input for each technology and stage. Default headcounts are the sum of the previous two categories; wage, PAYE and fiscal calculations are unchanged at default settings.

## Retained from v10

- Removed the Download data section and all CSV/JSON download buttons, including the zero-duration fallback. Results remain visible in the app.

## Retained from v9

- One top-level technology selector controls all inputs, charts, fiscal results. All five sets of assumptions are kept in session state; changing technology does not reset the previous one. General assumptions remain global.
- Four workflow tabs: Market assumptions, Tax incentives, Company dynamics and Results. Tax and company inputs are grouped by stage; the introduction provides a step-by-step guide. Every editable variable has a dedicated help tooltip.
- Tax bands, VAT, levy switches, CIT, effective PAYE, stage durations and chart choices use dropdowns. Numeric fields are used for costs, wages, sales, workers, firm counts, gross profit margin, exchange rate and start year to permit precise entry. No sliders remain.
- Effective PAYE presets (0%, 12.5%, 25%) are explicitly labelled in the dropdown; all prior half-percentage-point options remain available.
- At v9, underlying model equations and defaults were unchanged. Results and fiscal recovery year are now technology-specific; the earlier 2036 recovery date was for the combined five-technology scenario, not necessarily an individual technology. The model API still supports all-technology calculations by default.

## Retained from v8

- Default exchange rate: UGX 4,330 per USD (user-supplied; editable).
- Average wages per worker (UGX/year) and effective PAYE (%) are now driving inputs in each technology’s Early stage and Mid-stage company dynamics tabs, rather than global sidebar inputs. Both stages retain the previous defaults of UGX 3,120,000 and 25%.
- PAYE help explains the weighted wage-bill approach and includes a numerical example.
- Profit margin renamed Gross profit margin (%); the existing calculation is unchanged and applies the target margin to the full modelled cost base, including fixed costs and wages (not a strict accounting gross margin).

## Retained from v7

- Duty bands: 0%, 10%, 25%, 35% for each technology in each of the Baseline, Early stage and Mid-stage tax profiles.
- Switch infrastructure levy (1.5%), import declaration fee (1%) and legacy withholding tax (6%) on/off. VAT dropdown runs from 0 to 18% in 0.5 percentage-point increments; 0 means off, and 9% retains the original illustrative mid-stage assumption.
- Interactive stacked chart compares four duty bands on the selected technology and tax profile, with an accompanying exact breakdown table. Second chart shows the resulting final retail price in UGX/stove. The selected duty in the profile is identified on both charts. The other duty bands are sensitivity cases only, not automatically applied to the fiscal model.
- Company output tables distinguish VAT-inclusive final retail price, pre-VAT retail price, border cost including taxes, and the same-activity baseline retail price. Annual sales revenue remains VAT-exclusive.
- Effective PAYE dropdown ranges from 0% to 25% (0.5 percentage-point steps), with 0%, 12.5%, and 25% representing informal, 50% formal wage share, and fully formal scenarios, respectively. The default remains 25%; in v8 each stage and technology is independently editable.
- All active tax selections and PAYE flow into the calculations. Withholding is an exception: shown as an advance-tax item, not a stove-price cost or additional fiscal revenue.

## Tax calculation assumptions

The supplied chart is the basis for the import-cost demonstration, not an independently verified statutory tariff schedule. Let CIF be the imported product cost. Duty, infrastructure levy and import declaration fee are calculated on CIF. Import VAT is the selected rate multiplied by CIF plus the three border charges. With all levies active and VAT at 18%, the reference totals are:

| Duty | Import cost (% CIF) |
| --- | ---: |
| 0% | 120.95% |
| 10% | 132.75% |
| 25% | 150.45% |
| 35% | 162.25% |

The retail price includes CIF, non-VAT border charges, distribution calculated on the net landed cost, fixed costs, wage bill, the target gross profit margin and output VAT. Import VAT is assumed fully recoverable, so it is not added to the company cost and then charged a second time. A 0% VAT setting removes both import and output VAT; it does not represent exemption with nonrecoverable input VAT. The same assumptions apply to imported parts in the mid-stage. No special refund timing or other input VAT credits are modelled.

Fiscal relief = baseline border charges and gross output VAT minus scenario border charges and gross output VAT, calculated with the same company inputs and volumes. This signed difference permits higher tax rates to offset reductions. Output VAT represents the total VAT across the modelled import/retail chain, not VAT added to import VAT. The fiscal contribution indicator remains CIT + PAYE minus illustrative tax relief. This is not a causal incremental-revenue comparison against a different no-incentive economy. No additional sales or workers are inferred from policy changes. With the updated default assumptions, the illustrative cumulative balance crosses zero in 2036 rather than the original 2035.

PAYE is an effective rate on the total wage bill, not a statutory tax-bracket calculation. The formal-share labels assume the same 25% effective rate on formal wages, zero on informal wages; a 50% formal headcount share implies 50% formal wage share only if wages are equal. CIT retains the original simplified profit calculation.

## Model scope and verification

Original app is a simplified interpretation of `260826_Economic_Incentives_Final model_V2.xlsm` (not included), covering Ethanol, LPG, Electricity, Biogas and Biomass. Company defaults have been revised as described above; wage, CIT and industry defaults are retained; the exchange rate is updated to 4,330 UGX/USD. Baseline duty remains 10%, early-stage duty 10% with other taxes off, mid-stage duty 10% with 9% VAT. The new import declaration fee defaults to 1% in baseline and zero in the incentive stages. The original demonstration assumes increased sales and staffing in the mid-stage; these are user-editable scenario assumptions.

Before official policy use, verify tariff classifications, actual levy bases, VAT exemption/zero-rating and credits, withholding, statutory PAYE, CIT deductions and the source workbook. The revised model has automated tests in `tests/test_model.py`.

```bash
python -m pip install pytest
python -m pytest -q
```
