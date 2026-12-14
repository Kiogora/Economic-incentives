"""Simplified illustrative fiscal model for conference discussion.

Uses direct business assumptions, never estimates extra sales or workers caused by incentives.
Tax relief is shown separately from CIT and PAYE. Not an audited replica of the XLSM.
"""
from dataclasses import dataclass
import pandas as pd

TECHS = ('Ethanol', 'LPG', 'Electricity', 'Biogas', 'Biomass')
TAX_NAMES = ('Import duty (%)', 'VAT (%)', 'Infrastructure levy (%)', 'Withholding tax (%)', 'Import declaration fee (%)')
DUTY_OPTIONS = (0, 10, 25, 35)
FINANCING_OPTIONS = ('Without customer financing', 'With customer financing')

def margin_benchmark_label(value, financing):
    low, high = (35, 50) if financing == FINANCING_OPTIONS[1] else (25, 35)
    band = 'Best practice' if value > high else 'Good' if value >= low else 'Can be improved'
    return f'{value:g}% — {band}'

FIXED_COST_TARGETS = {'company_early': 0.10, 'company_mid': 0.05}
COMPANY_NAMES = ('Imported stoves/part costs - CIF value (USD/stove)', 'Shipping and distribution (% of landed cost)',
                 'Annual fixed costs (USD/firm)',
                 'Annual stove sales (stoves/firm)', 'Total workers (per firm)', 'Gross profit margin (%)',
                 'Average wages per worker (UGX/year)', 'Effective PAYE (%)')
INDUSTRY_NAMES = ('Number of firms - early stage', 'Number of firms - mid-stage',
                  'Early stage (years)', 'Mid-stage (years)')


def frame(rows):
    return pd.DataFrame(rows, index=TECHS).T.astype(float)


def defaults():
    baseline = {TAX_NAMES[0]:[10]*5,TAX_NAMES[1]:[18]*5,
                TAX_NAMES[2]:[1.5]*5,TAX_NAMES[3]:[6]*5,TAX_NAMES[4]:[1]*5}
    early = {k:v.copy() for k,v in baseline.items()}
    for k in TAX_NAMES[1:]: early[k]=[0]*5
    mid = {k:v.copy() for k,v in early.items()}
    # Demonstration policy: partial VAT restoration in the mid-stage (9% vs 18% baseline).
    # Without a reduction in continuing VAT relief, expanding sales alone can deepen
    # the fiscal shortfall. This is an editable scenario choice, not a workbook fact.
    mid[TAX_NAMES[1]]=[9]*5
    # Convert legacy shipping amounts to shares of default landed cost, excluding VAT.
    early_co = {
        COMPANY_NAMES[0]:[20,40,45,2035,10],
        COMPANY_NAMES[1]:[round(100*shipping/(cif*1.10),2) for shipping,cif in zip([2,3,4,75,1],[20,40,45,2035,10])],
        COMPANY_NAMES[2]:[0]*5,
        COMPANY_NAMES[3]:[10000,10000,10000,1000,50000],
        COMPANY_NAMES[4]:[30]*5,
        COMPANY_NAMES[5]:[40]*5,
        COMPANY_NAMES[6]:[3120000]*5,
        COMPANY_NAMES[7]:[25]*5,
    }
    mid_co = {k:v.copy() for k,v in early_co.items()}
    mid_co[COMPANY_NAMES[3]]=[12000,30000,15000,800,40000]
    # Demonstration recovery drivers: double mid-stage stove sales and workforce.
    mid_co[COMPANY_NAMES[3]]=[v*2 for v in mid_co[COMPANY_NAMES[3]]]
    mid_co[COMPANY_NAMES[4]]=[100,500,250,100,2000]
    industry={INDUSTRY_NAMES[0]:[10,10,3,5,20], INDUSTRY_NAMES[1]:[10,10,3,5,20],
              INDUSTRY_NAMES[2]:[7]*5,INDUSTRY_NAMES[3]:[3]*5}
    tables = dict(tax_baseline=frame(baseline),tax_early=frame(early),tax_mid=frame(mid),
                  company_early=frame(early_co),company_mid=frame(mid_co),industry=frame(industry))
    # Calibrate the initial absolute budgets at default activity, tax and FX only.
    for key, tax_key in [('company_early', 'tax_early'), ('company_mid', 'tax_mid')]:
        for tech in TECHS:
            tables[key].at[COMPANY_NAMES[2], tech] = calibrated_fixed_cost_usd(
                tables[key][tech], tables[tax_key][tech], Settings(), FIXED_COST_TARGETS[key])
    return tables


@dataclass(frozen=True)
class Settings:
    fx:float=4330.0
    cit_pct:float=30.0
    start_year:int=2027


def validate(tables, settings):
    if settings.fx<=0 or not 0<=settings.cit_pct<=100:
        raise ValueError('Check exchange rate and CIT inputs.')
    for k,tab in tables.items():
        if list(tab.columns)!=list(TECHS) or not tab.notna().all().all() or (tab<0).any().any():
            raise ValueError(f'Invalid table: {k}')
        for row in tab.index:
            if '(%)' in row and (tab.loc[row]>100).any():
                raise ValueError(f'{row} cannot exceed 100%.')
    for phase in ('tax_baseline','tax_early','tax_mid'):
        if not tables[phase].loc[TAX_NAMES[0]].isin(DUTY_OPTIONS).all():
            raise ValueError('Import duty must be 0%, 10%, 25% or 35%.')
    for phase in ('company_early','company_mid'):
        if (tables[phase].loc[COMPANY_NAMES[5]]>=95).any():
            raise ValueError('Gross profit margin must be below 95%.')
        if (tables[phase].loc[COMPANY_NAMES[7]]>25).any():
            raise ValueError('Effective PAYE must be between 0% and 25%.')
    if (tables['industry'].loc[list(INDUSTRY_NAMES[2:])]>40).any().any():
        raise ValueError('Stage duration cannot exceed 40 years.')


def import_breakdown(cif, tax):
    """Chart-based import tax assumptions; withholding is not a price cost."""
    duty = cif * float(tax[TAX_NAMES[0]]) / 100
    levy = cif * float(tax[TAX_NAMES[2]]) / 100
    declaration = cif * float(tax[TAX_NAMES[4]]) / 100
    vat_rate = float(tax[TAX_NAMES[1]]) / 100
    return {
        'Product value': cif,
        'Customs duty': duty,
        'Infrastructure levy': levy,
        'Import declaration fee': declaration,
        'VAT on product value': cif * vat_rate,
        'VAT on duties and levies': (duty + levy + declaration) * vat_rate,
    }


def calibrated_fixed_cost_usd(co, tax, settings, target):
    """Initial fixed non-wage overhead budget for target share of pre-VAT revenue.

    Revenue = (other costs + fixed overhead) / (1 - margin).
    Solve for fixed overhead, rather than applying the ratio to old revenue.
    """
    margin = float(co[COMPANY_NAMES[5]]) / 100
    if not 0 <= target < 1 - margin:
        raise ValueError('Overhead target must be below one minus the profit margin.')
    cif = float(co[COMPANY_NAMES[0]]) * float(co[COMPANY_NAMES[3]]) * settings.fx
    imp = import_breakdown(cif, tax)
    landed = sum(imp[k] for k in ('Product value', 'Customs duty', 'Infrastructure levy', 'Import declaration fee'))
    wages = float(co[COMPANY_NAMES[4]]) * float(co[COMPANY_NAMES[6]])
    other = landed * (1 + float(co[COMPANY_NAMES[1]]) / 100) + wages
    return target * other / (1 - margin - target) / settings.fx


def calculate_company(co, tax, baseline_tax, firms, settings):
    """Annual technology calculation in UGX; same business inputs in both tax cases.

    Import VAT is assumed fully creditable against output VAT when VAT applies.
    A 0% VAT scenario removes both import and output VAT. This is not an exemption
    with irrecoverable input VAT. Withholding remains a separate cash-flow item.
    """
    fx=settings.fx
    units=float(co[COMPANY_NAMES[3]])*firms
    cif=units*float(co[COMPANY_NAMES[0]])*fx
    shipping_pct=float(co[COMPANY_NAMES[1]])/100
    fixed=firms*float(co[COMPANY_NAMES[2]])*fx
    workers=firms*float(co[COMPANY_NAMES[4]])
    average_wage=float(co[COMPANY_NAMES[6]])
    paye_pct=float(co[COMPANY_NAMES[7]])
    wages=workers*average_wage
    operating=fixed+wages
    margin=float(co[COMPANY_NAMES[5]])/100

    def price_case(rates):
        imp=import_breakdown(cif,rates)
        border_nonvat=sum(imp[k] for k in ('Customs duty','Infrastructure levy','Import declaration fee'))
        import_vat=imp['VAT on product value']+imp['VAT on duties and levies']
        landed=cif+border_nonvat
        shipping=landed*shipping_pct
        cost=landed+shipping+operating
        sales=cost/(1-margin) if units else 0
        output_vat=sales*float(rates[TAX_NAMES[1]])/100
        return imp,border_nonvat,import_vat,cost,sales,output_vat,landed,shipping

    imp,border_nonvat,import_vat,total_cost,sales,vat,landed,shipping=price_case(tax)
    _,base_border,_,_,base_sales,base_vat,_,_=price_case(baseline_tax)
    profit=max(sales-total_cost,0)
    cit=profit*settings.cit_pct/100
    paye=wages*paye_pct/100
    # Same volumes and inputs: a signed difference permits higher taxes to offset relief.
    tax_relief=base_border+base_vat-border_nonvat-vat
    withholding=cif*float(tax[TAX_NAMES[3]])/100
    per_unit=lambda value: value/units if units else 0
    return {
        'Average wages per worker (UGX/year)':average_wage,'Effective PAYE (%)':paye_pct,
        'Annual fixed costs (UGX)':fixed, 'Fixed costs as share of revenue (%)':100*fixed/sales if sales else float('nan'),
        'Annual stove sales':units,'Annual wages (UGX)':wages,'Annual sales revenue (UGX)':sales,'Workers':workers,'Total company costs (UGX)':total_cost,
        'Selling price per stove (UGX)':per_unit(sales+vat),
        'Selling price before VAT (UGX)':per_unit(sales),
        'Baseline selling price per stove (UGX)':per_unit(base_sales+base_vat),
        'Price change vs baseline (UGX/stove)':per_unit(sales+vat-base_sales-base_vat),
        'Landed cost excl. recoverable VAT (UGX/stove)':per_unit(landed),
        'Shipping and distribution (UGX/stove)':per_unit(shipping),
        'Import cost incl. taxes (UGX/stove)':per_unit(sum(imp.values())),
        'Profit before CIT (UGX)':profit,'CIT (UGX)':cit,'PAYE (UGX)':paye,
        'Import duty (UGX)':imp['Customs duty'],'Infrastructure levy (UGX)':imp['Infrastructure levy'],
        'Import declaration fee (UGX)':imp['Import declaration fee'],
        'Import VAT (UGX)':import_vat,'VAT (UGX)':vat,
        'Net domestic VAT after import credit (UGX)':vat-import_vat,
        'Withholding tax (UGX; shown only)':withholding,
        'Tax relief (UGX)':tax_relief,
        'CIT + PAYE (UGX)':cit+paye,
        'Fiscal contribution after relief (UGX)':cit+paye-tax_relief,
    }


def simulate(tables, settings, technologies=None):
    """Return annual totals and detail for selected technologies (all by default)."""
    validate(tables,settings)
    selected=tuple(TECHS if technologies is None else technologies)
    if not selected or len(set(selected)) != len(selected) or any(t not in TECHS for t in selected):
        raise ValueError('Select one or more distinct supported technologies.')
    records=[]
    industry=tables['industry']
    years_max=int((industry.loc[INDUSTRY_NAMES[2],list(selected)]+industry.loc[INDUSTRY_NAMES[3],list(selected)]).max())
    for yr in range(years_max):
        for tech in selected:
            early=int(industry.at[INDUSTRY_NAMES[2],tech]);mid=int(industry.at[INDUSTRY_NAMES[3],tech])
            if yr>=early+mid:continue
            phase='Early stage' if yr<early else 'Mid-stage'
            is_early=yr<early
            firms=float(industry.at[INDUSTRY_NAMES[0] if is_early else INDUSTRY_NAMES[1],tech])
            co=tables['company_early' if is_early else 'company_mid'][tech]
            tax=tables['tax_early' if is_early else 'tax_mid'][tech]
            result=calculate_company(co,tax,tables['tax_baseline'][tech],firms,settings)
            records.append({'Year':settings.start_year+yr,'Technology':tech,'Stage':phase,
                            'Number of firms':firms,**result})
    details=pd.DataFrame(records)
    if details.empty:return pd.DataFrame(),details
    annual=details.groupby('Year',as_index=False)[['CIT (UGX)','PAYE (UGX)','CIT + PAYE (UGX)',
             'Tax relief (UGX)','Fiscal contribution after relief (UGX)']].sum()
    annual['Cumulative fiscal contribution (UGX)']=annual['Fiscal contribution after relief (UGX)'].cumsum()
    return annual,details


# Currency presentation helpers (embedded for standalone deployment).
"""Presentation currency conversions; model values retain their original units."""

MONEY_INPUTS = {COMPANY_NAMES[0]: 'USD', COMPANY_NAMES[2]: 'USD', COMPANY_NAMES[6]: 'UGX'}


def convert(value, source, target, fx):
    if source == target:
        return value
    if source == 'USD' and target == 'UGX':
        return value * fx
    if source == 'UGX' and target == 'USD':
        return value / fx
    raise ValueError('Unsupported currency')


def input_display(row, value, currency, fx):
    """Round for display only; never write this back without an explicit edit."""
    return round(convert(value, MONEY_INPUTS[row], currency, fx))


def commit_money_input(tables, key, row, technology, value, currency, fx):
    tables[key].at[row, technology] = convert(value, currency, MONEY_INPUTS[row], fx)


def money_label(label, currency):
    return label.replace('UGX', currency).replace('USD', currency)


def main():
    import plotly.express as px
    import plotly.graph_objects as go
    import streamlit as st

    # Source links are also exposed in a collapsed guide panel for easy navigation.
    REFERENCES = {
        'cet': '[EAC — Common External Tariff and schedules](https://www.eac.int/documents/category/eac-common-external-tariff)',
        'bands': '[EAC — four CET bands](https://www.eac.int/achievementsat25/customsunionat25)',
        'vat': '[Uganda Revenue Authority (URA) — VAT](https://ura.go.ug/en/value-added-tax-vat/)',
        'levies': '[External Trade (Amendment) Act, 2025, Act 12, s. 3 (inserting ss. 3A–3B)](https://media.ulii.org/media/legislation/132078/source_file/a3da196284345a69/ug-act-2025-12-publication-document.pdf)',
        'levies_update': '[2026 amendments and exemptions — PwC Uganda](https://taxsummaries.pwc.com/uganda/corporate/significant-developments)',
        'wht': '[URA — withholding tax](https://ura.go.ug/en/witholding-tax/)',
        'cit': '[URA — corporation tax](https://ura.go.ug/en/corporation-tax/)',
        'paye': '[URA — revised PAYE bands effective 1 July 2026](https://ura.go.ug/en/changes-to-paye-return-form-following-the-income-tax-amendment-act-2026/)',
        'customs': '[URA — import and export FAQs](https://ura.go.ug/en/import-export-faqs/)',
        'overhead': '[Sharma et al. (2024), GDC/Hystra, KPI 19, pp. 57–59](https://www.globaldistributorscollective.org/wp-content/uploads/2024/12/GDC-Benchmarking-Report-V3.pdf#page=57)',
        'margin': '[Sharma et al. (2024), GDC/Hystra, KPI 5, pp. 16–17](https://www.globaldistributorscollective.org/wp-content/uploads/2024/12/GDC-Benchmarking-Report-V3.pdf#page=16)',
    }

    def sourced_help(definition, basis, *refs):
        text = definition + '\n\n**Basis:** ' + basis
        if refs:
            text += '\n\n**Reference:** ' + ' · '.join(REFERENCES[r] for r in refs)
        return text

    st.set_page_config(page_title='Clean Cooking Tax Incentives',page_icon='🔥',layout='wide',initial_sidebar_state='expanded')
    st.markdown("""<style>.block-container{padding-top:2rem;max-width:1150px}
[data-testid="stMetric"]{border:1px solid #e1e5ec;border-radius:8px;padding:12px}
</style>""",unsafe_allow_html=True)
    if 'tables' not in st.session_state: st.session_state.tables=defaults()
    if 'reset_no' not in st.session_state: st.session_state.reset_no=0
    if 'financing_context' not in st.session_state: st.session_state.financing_context={}
    st.title('Clean Cooking Tax Incentives Simulator')
    st.caption('Uganda · EED Advisory | Technology-specific fiscal scenario analysis')
    st.markdown('Explore how tax incentives affect stove prices and government revenue during the early and mid-stage development of a clean cooking market.')
    with st.expander('User guide — how to use this simulator',expanded=True):
        st.markdown("""1. **Select a technology** below. All inputs, prices, charts and fiscal results will refer only to that technology. Switch technologies at any time; your edits are retained for this session.
2. **Market assumptions:** enter the number of firms and duration of each stage. In the sidebar, select USD or UGX for all monetary inputs and results, and adjust the exchange rate, corporate income tax (CIT) and start year if needed. Currency switching preserves underlying values; amounts are displayed to zero decimal places.
3. **Tax incentives:** set a baseline (reference tax regime), then choose the early- and mid-stage duties, VAT and levies. The baseline is used to calculate price differences and illustrative tax relief at the same level of activity.
4. **Company dynamics:** enter CIF costs, shipping and distribution as a share of landed cost, non-wage fixed costs, annual sales, employment, average annual wages and effective PAYE for a representative firm in each stage. Default fixed costs are calibrated to 10% of pre-VAT revenue in the early stage and 5% in the mid-stage. The absolute budgets remain editable and fixed when other assumptions change. The model assumes all firms within that technology and stage have these characteristics.
5. **Results:** review the per-stove retail price, duty sensitivity, annual tax receipts and cumulative fiscal contribution. Charts recalculate automatically as inputs change.

Hover over or tap the **?** beside an input label for its definition, unit, modelling basis and source link where available. All external links are also available in the collapsed References and assumptions panel below. Use **Reset all inputs** to restore demonstration defaults for all five technologies.

**Interpretation:** fiscal contribution = CIT + PAYE − illustrative tax relief. The indicator compares fiscal receipts and relief under the selected scenario. Enter sales and employment assumptions to explore alternative market growth pathways.""")
    with st.expander('References and assumptions', expanded=False):
        st.markdown('**Statutory and administrative references** — tariff schedules, tax rates and eligibility provisions.')
        st.markdown('\n'.join('- ' + REFERENCES[k] for k in ('cet','bands','vat','levies','levies_update','wht','cit','paye','customs')))
        st.markdown('**Business benchmarks** — last-mile distribution and enterprise cost structures.')
        st.markdown('\n'.join('- ' + REFERENCES[k] for k in ('overhead','margin')))
        st.markdown('**Scenario assumptions:** CIF values, shipping shares, sales, employment, wages, firm counts and stage durations can be tailored to each technology and market development stage. Reference exchange rate: 4,330 UGX/USD (14 December 2026). Effective PAYE represents the share of the aggregate wage bill collected as income tax.')
    technology=st.selectbox('Select clean cooking technology',TECHS,key='selected_technology',help='Choose the technology to edit and analyse. Switching preserves each technology’s assumptions and updates all displayed results.')
    with st.sidebar:
        st.header('General assumptions')
        currency=st.selectbox('Working currency', ['UGX','USD'],key=f'currency-{st.session_state.reset_no}',help='Display and enter all monetary amounts in UGX or USD. Switching currencies converts values at the exchange rate below without changing stored assumptions. All monetary amounts are displayed to zero decimal places.')
        fx=st.number_input('Exchange rate (UGX per USD)',value=Settings().fx,min_value=1.0,step=25.0,key=f'fx-{st.session_state.reset_no}',help=sourced_help('Ugandan shillings per US dollar. Converts monetary inputs and results between USD and UGX. CIF and fixed costs are stored in USD; wages are stored in UGX.', 'Reference exchange rate: 4,330 UGX/USD, 14 December 2026. Editable for alternative exchange-rate scenarios.'))
        cit=st.selectbox('Corporate income tax (CIT, %)',list(range(51)),index=30,format_func=lambda x:f'{x}%',key=f'cit-{st.session_state.reset_no}',help=sourced_help('Corporate income tax applied to positive modelled profit before CIT. Calculated before separate statutory deductions and loss adjustments.', 'URA publishes a standard company rate of 30%; other selectable rates are policy scenarios.', 'cit'))
        year=st.number_input('First year',min_value=2020,max_value=2100,value=2027,key=f'year-{st.session_state.reset_no}',help=sourced_help('Calendar year in which the first active stage begins. Stage durations determine the remaining simulation years.', 'Default scenario commencement year: 2027.'))
        st.divider()
        if st.button('Reset all inputs',use_container_width=True,help='Restore the default assumptions for every technology and the general settings. This discards unsaved edits.'):
            st.session_state.tables=defaults();st.session_state.financing_context={};st.session_state.reset_no+=1;st.rerun()
        st.caption('General assumptions apply to all technologies. Technology-specific assumptions remain independent.')
    settings=Settings(fx=fx,cit_pct=cit,start_year=int(year))

    def display_money(value):
        return convert(value,'UGX',currency,fx)

    def display_label(label):
        return money_label(label,currency)

    def money_hover():
        return f'{currency} %{{y:,.0f}}<extra>%{{fullData.name}}</extra>'

    HELP={
        INDUSTRY_NAMES[0]:'Number of representative firms operating in each early-stage year. Multiplies company-level sales, employment, taxes and relief.',
        INDUSTRY_NAMES[1]:'Number of representative firms operating in each mid-stage year. Multiplies company-level results; independent of the early-stage count.',
        INDUSTRY_NAMES[2]:'Number of consecutive years under early-stage assumptions. Select 0 to skip this stage.',
        INDUSTRY_NAMES[3]:'Number of consecutive years following the early stage under mid-stage assumptions. Select 0 to skip this stage.',
        TAX_NAMES[0]:'Customs duty as a percentage of imported product value (CIF). It increases the cost base and the import VAT base. Choose the tariff band applicable to the scenario.',
        TAX_NAMES[1]:'VAT applied to CIF plus duty and levies at import, and to the selling price before VAT at retail. Import VAT is assumed recoverable. 0% removes both import and output VAT; it is not an exemption with unrecoverable input VAT.',
        TAX_NAMES[2]:'Infrastructure levy on CIF. Select 1.5% to include it or 0% to remove it; it also enters the import VAT base.',
        TAX_NAMES[3]:'Legacy 6% withholding tax on CIF, shown separately as an advance tax/cash-flow item. It is not added to stove price or fiscal contribution.',
        TAX_NAMES[4]:'Import declaration fee on CIF. Select 1% to include it or 0% to remove it; it also enters the import VAT base.',
        COMPANY_NAMES[0]:'Imported stove or imported component cost per finished stove, including cost, insurance and freight to the import point (CIF), before border taxes. Enter in the selected working currency; internally stored in USD using the exchange rate.',
        COMPANY_NAMES[1]:'Post-import shipping and distribution as a percentage of landed cost (CIF + customs duty + infrastructure levy + import declaration fee, excluding recoverable VAT and advance withholding tax). Recalculates for every tax scenario. CIF already includes freight to the import point.',
        COMPANY_NAMES[2]:'Annual non-wage overheads (e.g. rent, utilities, office supplies and administration excluding salaries), excluding costs already entered elsewhere. Default budgets target 10% of pre-VAT revenue in the early stage and 5% in the mid-stage. Enter an absolute annual amount per firm; it stays fixed when other assumptions change. Stored in USD.',
        COMPANY_NAMES[3]:'Number of finished stoves sold by one firm each year. Used to calculate revenue and spread annual fixed costs and wages across stoves. Sales volumes can be varied to explore alternative market growth pathways.',
        COMPANY_NAMES[4]:'Combined number of direct and indirect workers per representative firm. Count each worker once; all are included in the modelled wage bill.',
        COMPANY_NAMES[5]:'Target gross profit margin used in the scenario pricing formula: pre-VAT price = total modelled cost ÷ (1 − margin), with wages and fixed overheads included in modelled cost. GDC KPI 5 uses product cost (COGS); select a benchmark-informed target for the pricing scenario.',
        COMPANY_NAMES[6]:'Average annual gross wage per worker, before PAYE, in the selected working currency; internally stored in UGX. Applies to all workers in this stage; total wage bill = workers × average wage.',
        COMPANY_NAMES[7]:'Effective PAYE is the fraction of the total gross wage bill paid to government as employee income tax. Assuming formal wages are taxed at 25% and informal wages at 0%, 0% means fully informal, 12.5% means half the wage bill is formal, and 25% means fully formal. This is an aggregate wage-bill rate for fiscal scenario analysis.',
    }


    # Explicit provenance for every editable market, tax and company assumption.
    PROVENANCE = {
        INDUSTRY_NAMES[0]: ('Early-stage market scale assumption.', ()),
        INDUSTRY_NAMES[1]: ('Mid-stage market scale assumption.', ()),
        INDUSTRY_NAMES[2]: ('Default policy scenario: 7 years.', ()),
        INDUSTRY_NAMES[3]: ('Default policy scenario: 3 years.', ()),
        TAX_NAMES[0]: ('EAC CET bands: 0%, 10%, 25% and 35%. The default scenario uses 10%; the applicable tariff depends on HS classification, origin and exemptions.', ('bands','cet')),
        TAX_NAMES[1]: ('URA standard rate: 18%. The early- and mid-stage scenarios use 0% and 9% respectively, with VAT compounding on the selected border charges.', ('vat',)),
        TAX_NAMES[2]: ('General 1.5% rate under the 2025 amendment, subject to exemptions and subsequent amendments. Apply the rate or relief relevant to the appliance scenario.', ('levies','levies_update')),
        TAX_NAMES[3]: ('URA describes a general import withholding rate of 6%, subject to exemptions, and treats import withholding as creditable. Shown separately as an advance payment for scenario comparison.', ('wht',)),
        TAX_NAMES[4]: ('General 1% fee under the 2025 amendment, subject to exemptions and subsequent amendments. Apply the rate or relief relevant to the appliance scenario.', ('levies','levies_update')),
        COMPANY_NAMES[0]: ('Technology-specific CIF cost assumptions. See URA customs valuation guidance for the cost base.', ('customs',)),
        COMPANY_NAMES[1]: ('Technology-specific distribution cost shares calibrated to the initial landed-cost assumptions.', ()),
        COMPANY_NAMES[2]: ('GDC/Hystra best-practice overhead ranges: 10–25% for fast-growing and 5–10% for stable distributors. The model adopts the lower ends as non-wage overhead targets, accounting for wages separately.', ('overhead',)),
        COMPANY_NAMES[3]: ('Technology- and stage-specific annual sales scenario.', ()),
        COMPANY_NAMES[4]: ('Technology- and stage-specific employment scenario. All workers enter the wage bill.', ()),
        COMPANY_NAMES[5]: ('GDC/Hystra KPI 5 for durable goods: without financing, 25–35% is good and above 35% is best practice; with financing, 35–50% is good and above 50% is best practice. The 40% default is informed by these ranges.', ('margin',)),
        COMPANY_NAMES[6]: ('Default average wage: UGX 3,120,000/year. Adjust by technology and market stage to reflect the workforce wage profile.', ('paye',)),
        COMPANY_NAMES[7]: ('Effective PAYE combines workforce formalisation and average tax incidence across the wage bill. Select a rate suited to the wage profile; the URA schedule provides individual income tax thresholds and bands.', ('paye',)),
    }
    HELP[TAX_NAMES[3]] = HELP[TAX_NAMES[3]].replace('Legacy 6%', 'Selected 6%')
    HELP = {row: sourced_help(definition, PROVENANCE[row][0], *PROVENANCE[row][1]) for row, definition in HELP.items()}

    def percent_label(v): return f'{v:g}%'
    def paye_label(v):
        tags={0:'fully informal',12.5:'semi-formal (50% of wages formal)',25:'fully formal'}
        return f'{v:g}% — {tags[v]}' if v in tags else f'{v:g}%'

    def edit_input(key,row,host):
        tab=st.session_state.tables[key]
        raw=float(tab.at[row,technology])
        label=display_label(row) if row in MONEY_INPUTS else row
        widget_key=f'{st.session_state.reset_no}-{key}-{row}-{technology}'
        if row in MONEY_INPUTS:
            widget_key+=f'-{currency}-{fx}'
            # Only explicit widget changes update the canonical value. Merely displaying
            # a rounded conversion must not change assumptions or fiscal results.
            def save_money():
                commit_money_input(st.session_state.tables,key,row,technology,st.session_state[widget_key],currency,fx)
            host.number_input(label,min_value=0,value=input_display(row,raw,currency,fx),step=1 if currency=='USD' else 100,key=widget_key,help=HELP[row],format='%d',on_change=save_money)
            return
        options=None; fmt=percent_label
        if row==TAX_NAMES[0]: options=list(DUTY_OPTIONS)
        elif row==TAX_NAMES[1]: options=[i/2 for i in range(37)]
        elif row==TAX_NAMES[2]: options=[0.,1.5]
        elif row==TAX_NAMES[3]: options=[0.,6.]
        elif row==TAX_NAMES[4]: options=[0.,1.]
        elif row==COMPANY_NAMES[7]: options=[i/2 for i in range(51)];fmt=paye_label
        elif row==COMPANY_NAMES[5]:
            context_key=(key,technology)
            context=st.session_state.financing_context.get(context_key,FINANCING_OPTIONS[0])
            options=list(range(95));fmt=lambda v:margin_benchmark_label(v,context)
        elif row in INDUSTRY_NAMES[2:]: options=list(range(41));fmt=lambda x:f'{x} year'+('' if x==1 else 's')
        if options is not None:
            if raw not in options: options=sorted(set(options+[raw]))
            new=host.selectbox(label,options,index=options.index(raw),format_func=fmt,key=widget_key,help=HELP[row])
        elif row==COMPANY_NAMES[1]:
            new=host.number_input(label,min_value=0.,value=raw,step=.5,key=widget_key,help=HELP[row],format='%.2f')
        elif row in (*INDUSTRY_NAMES[:2],*COMPANY_NAMES[3:5]):
            new=host.number_input(label,min_value=0,value=int(raw),step=1,key=widget_key,help=HELP[row])
        else:
            raise ValueError(f'Unrecognised input: {row}')
        tab.at[row,technology]=new

    def edit_grid(key,rows):
        for i in range(0,len(rows),2):
            cols=st.columns(2)
            for row,col in zip(rows[i:i+2],cols): edit_input(key,row,col)

    market_tab,taxes_tab,company_tab,results_tab=st.tabs(['1. Market assumptions','2. Tax incentives','3. Company dynamics','4. Results'])
    with market_tab:
        st.subheader(f'{technology} | Market assumptions')
        st.caption('Set the scale and duration of each stage. Inputs are specific to the selected technology.')
        early,mid=st.columns(2)
        with early:
            st.markdown('**Early stage**')
            edit_input('industry',INDUSTRY_NAMES[0],st)
            edit_input('industry',INDUSTRY_NAMES[2],st)
        with mid:
            st.markdown('**Mid-stage**')
            edit_input('industry',INDUSTRY_NAMES[1],st)
            edit_input('industry',INDUSTRY_NAMES[3],st)
        st.caption('Defaults represent a phased market development and fiscal incentive scenario.')
    with taxes_tab:
        st.subheader(f'{technology} | Tax incentives')
        st.caption('Choose a reference tax regime and two incentive regimes. Zero switches a tax off.')
        for tab,key in zip(st.tabs(['Baseline','Early stage','Mid-stage']),['tax_baseline','tax_early','tax_mid']):
            with tab:
                edit_grid(key,[TAX_NAMES[i] for i in (0,1,2,4,3)])
        st.caption('Tooltips link to the applicable tax schedules and reference rates. Choose regimes reflecting appliance classification and the proposed incentives. Withholding is displayed separately; import VAT is assumed recoverable.')
    with company_tab:
        st.subheader(f'{technology} | Company dynamics')
        st.caption('Enter inputs for one representative firm. Early and mid-stage assumptions are independent.')
        with st.expander('Effective PAYE explained'):
            st.markdown(f"""Effective PAYE is the percentage of the **entire gross wage bill** collected as employee income tax. The model assumes 25% effective tax on formal wages and 0% on informal wages.

    | Scenario | Formal share of wage bill | Effective PAYE |
    |---|---:|---:|
    | Fully informal | 0% | 0% |
    | Semi-formal | 50% | 12.5% |
    | Fully formal | 100% | 25% |

    For a {currency} {display_money(312_000_000):,.0f} annual wage bill, 12.5% effective PAYE yields {currency} {display_money(39_000_000):,.0f}. A 50% formal headcount implies a 50% formal wage share only if average wages are equal. Select an effective rate reflecting the distribution of earnings and tax liability across workers. The [URA resident PAYE schedule effective 1 July 2026](https://ura.go.ug/en/changes-to-paye-return-form-following-the-income-tax-amendment-act-2026/) provides a monthly nil-rate threshold of UGX 335,000 and progressive rates above it. The aggregate effective-rate approach supports sensitivity analysis across workforce profiles.""")
        for tab,key in zip(st.tabs(['Early stage','Mid-stage']),['company_early','company_mid']):
            with tab:
                st.markdown('**Unit and operating costs**')
                edit_grid(key,COMPANY_NAMES[:3])
                st.markdown('**Sales and employment**')
                edit_grid(key,COMPANY_NAMES[3:5])
                st.markdown('**Wages and profitability**')
                edit_grid(key,[COMPANY_NAMES[6],COMPANY_NAMES[7]])
                context_key=(key,technology)
                context=st.session_state.financing_context.get(context_key,FINANCING_OPTIONS[0])
                financing_col,margin_col=st.columns(2)
                st.session_state.financing_context[context_key]=financing_col.selectbox('Customer financing (margin benchmark)',FINANCING_OPTIONS,index=FINANCING_OPTIONS.index(context),key=f'financing-{st.session_state.reset_no}-{key}-{technology}',help=sourced_help('Select whether the firm offers customer credit or instalment financing. This changes the GDC benchmark labels for the margin dropdown; the chosen margin drives pricing.', 'GDC KPI 5 differentiates benchmarks by customer financing. Financing cash flows are outside this pricing model.', 'margin'))
                edit_input(key,COMPANY_NAMES[5],margin_col)
                stage_tax = 'tax_early' if key == 'company_early' else 'tax_mid'
                values = calculate_company(st.session_state.tables[key][technology], st.session_state.tables[stage_tax][technology], st.session_state.tables['tax_baseline'][technology], 1, settings)
                ratio = values['Fixed costs as share of revenue (%)']
                ratio_text = f'{ratio:.1f}%' if pd.notna(ratio) else 'N/A (no sales revenue)'
                st.caption(f'Annual non-wage fixed costs as a share of pre-VAT revenue: **{ratio_text}** (default calibration target: {FIXED_COST_TARGETS[key]:.0%}).')
        with st.expander('Gross profit margin benchmarks'):
            st.markdown('The default 40% margin falls within the best-practice range for durable-goods distributors without customer financing and the good-performance range for those offering financing. Choose the financing context and a margin for each stage. The labels reference GDC KPI 5; the simulator applies the selected margin to its full modelled cost base. Customer financing changes the benchmark classification, not loan cash flows.')
            st.table(pd.DataFrame({'Without customer financing':['0–25%','25–35%','Above 35%'],'With customer financing':['0–35%','35–50%','Above 50%']},index=['Can be improved','Good','Best practice']))
            st.markdown(REFERENCES['margin'])
        with st.expander('Fixed cost assumptions and reference'):
            st.markdown('The default non-wage overhead budgets target 10% of annual revenue in the early stage and 5% in the mid-stage. These targets draw on the lower ends of the best-practice ranges in [GDC and Hystra (2024), Benchmarking KPIs for Last Mile Distributors, KPI 19](https://www.globaldistributorscollective.org/wp-content/uploads/2024/12/GDC-Benchmarking-Report-V3.pdf#page=57). Wages are accounted for separately in the model to avoid double counting. The absolute budgets are calibrated at the default company and tax assumptions and do not automatically vary with revenue or tax changes.')

    with results_tab:
        st.subheader(f'{technology} | Results')
        st.caption('All results below are for the selected technology only. Change inputs in the preceding tabs to recalculate.')
        st.markdown('**Representative firm: early and mid-stage comparison**')
        output_rows = {
            'Import cost incl. taxes (UGX/stove)': 'Import cost incl. taxes (UGX/stove)',
            'Landed cost excl. recoverable VAT (UGX/stove)': 'Landed cost excl. recoverable VAT (UGX/stove)',
            'Shipping and distribution (UGX/stove)': 'Shipping and distribution (UGX/stove)',
            'Retail price before VAT (UGX/stove)': 'Selling price before VAT (UGX)',
            'Final retail price incl. VAT (UGX/stove)': 'Selling price per stove (UGX)',
            'Baseline retail price (UGX/stove)': 'Baseline selling price per stove (UGX)',
            'Price change vs baseline (UGX/stove)': 'Price change vs baseline (UGX/stove)',
            'Annual fixed costs excl. wages (UGX/firm)': 'Annual fixed costs (UGX)',
            'Annual sales revenue excl. VAT (UGX/firm)': 'Annual sales revenue (UGX)',
            'Profit before CIT (UGX/firm)': 'Profit before CIT (UGX)',
            'PAYE (UGX/firm)': 'PAYE (UGX)',
            'CIT (UGX/firm)': 'CIT (UGX)',
            'Withholding tax (UGX/firm; shown only)': 'Withholding tax (UGX; shown only)',
        }
        out={}
        for stage,key,tax_key in [('Early stage','company_early','tax_early'),('Mid-stage','company_mid','tax_mid')]:
            vals=calculate_company(st.session_state.tables[key][technology],st.session_state.tables[tax_key][technology],st.session_state.tables['tax_baseline'][technology],1,settings)
            out[stage]={display_label(label):f'{display_money(vals[source]):,.0f}' for label,source in output_rows.items()}
            ratio=vals['Fixed costs as share of revenue (%)']
            out[stage]['Fixed costs as share of pre-VAT revenue (%)']=f'{ratio:.1f}%' if pd.notna(ratio) else 'N/A'
        st.dataframe(pd.DataFrame(out),use_container_width=True)
        st.caption('Per representative firm, per year. Retail price includes output VAT; import VAT is assumed recoverable. Distribution is calculated on landed cost excluding recoverable VAT. Baseline uses the same company assumptions, changing only taxes.')

        st.subheader('Stove price sensitivity to import duty')
        st.caption('Compare all four duty bands while holding the selected stage’s other tax rates and company assumptions constant. Changes to the tax tables above also update the fiscal model below.')
        profile=st.selectbox('Tax profile', ['Baseline','Early stage','Mid-stage'],help='Choose which stage’s tax rates and representative firm inputs are used in the four duty sensitivity cases. Baseline uses early-stage company inputs.')
        selected_tech=technology
        profile_keys={'Baseline':'tax_baseline','Early stage':'tax_early','Mid-stage':'tax_mid'}
        profile_tax=st.session_state.tables[profile_keys[profile]][selected_tech]
        company=st.session_state.tables['company_mid' if profile=='Mid-stage' else 'company_early'][selected_tech]
        baseline_tax=st.session_state.tables['tax_baseline'][selected_tech]
        selected_duty=int(profile_tax[TAX_NAMES[0]])
        labels=[f'{d}% duty'+(' (selected)' if d==selected_duty else '') for d in DUTY_OPTIONS]
        import_cases=[]; retail_cases=[]
        for duty_rate in DUTY_OPTIONS:
            rates=profile_tax.copy()
            rates[TAX_NAMES[0]]=duty_rate
            import_cases.append(import_breakdown(100,rates))
            retail_cases.append(calculate_company(company,rates,baseline_tax,1,settings))
        colors=['#bdc9d3','#305f83','#e2a84e','#a67b42','#438f83','#ab4b4b']
        fig_price=go.Figure()
        for component,color in zip(import_cases[0],colors):
            vals=[case[component] for case in import_cases]
            fig_price.add_bar(name=component,x=labels,y=vals,marker_color=color,
                              text=[f'{v:.2f}%' if v>=8 else '' for v in vals],textposition='inside',
                              hovertemplate='%{y:.2f}% of CIF<extra>%{fullData.name}</extra>')
        for x,case in zip(labels,import_cases):
            total=sum(case.values())
            fig_price.add_annotation(x=x,y=total,text=f'<b>{total:.2f}%</b>',showarrow=False,yshift=12)
        fig_price.update_layout(barmode='stack',height=420,margin=dict(l=10,r=10,t=35,b=10),
                                yaxis=dict(title='Import cost (% of CIF)',ticksuffix='%',range=[0,max(sum(c.values()) for c in import_cases)*1.15]),
                                legend=dict(orientation='h',y=-0.19),xaxis_title=None)
        import_tab,retail_tab=st.tabs(['Import cost breakdown (% of CIF)',f'Final retail price ({currency}/stove)'])
        with import_tab:
            st.plotly_chart(fig_price,use_container_width=True)
            breakdown=pd.DataFrame(import_cases,index=labels).T
            breakdown.loc['Total import cost']=breakdown.sum()
            st.dataframe(breakdown.style.format('{:.2f}%'),use_container_width=True)
        with retail_tab:
            fig_retail=go.Figure()
            pretax=[display_money(c['Selling price before VAT (UGX)']) for c in retail_cases]
            totals=[display_money(c['Selling price per stove (UGX)']) for c in retail_cases]
            fig_retail.add_bar(x=labels,y=pretax,name='Retail price before VAT',marker_color='#305f83',hovertemplate=money_hover())
            fig_retail.add_bar(x=labels,y=[t-p for t,p in zip(totals,pretax)],name='Output VAT',marker_color='#438f83',hovertemplate=money_hover())
            for x,total in zip(labels,totals):
                fig_retail.add_annotation(x=x,y=total,text=f'<b>{total:,.0f}</b>',showarrow=False,yshift=12)
            fig_retail.update_layout(barmode='stack',height=420,margin=dict(l=10,r=10,t=35,b=10),
                                    yaxis=dict(title=f'{currency} per stove',tickformat=',.0f',range=[0,max(1,max(totals)*1.15)]),legend=dict(orientation='h',y=-0.15))
            st.plotly_chart(fig_retail,use_container_width=True)
            st.caption('Retail price includes business costs and target gross profit margin. Import VAT is credited against output VAT; it is not added twice. Baseline profile uses early-stage company inputs.')
            price_rows=['Selling price before VAT (UGX)','Selling price per stove (UGX)','Baseline selling price per stove (UGX)','Price change vs baseline (UGX/stove)']
            st.dataframe(display_money(pd.DataFrame(retail_cases,index=labels)[price_rows].T).rename(index=display_label).style.format('{:,.0f}'),use_container_width=True)

        try: annual,details=simulate(st.session_state.tables,settings,technologies=[technology])
        except (ValueError,OverflowError) as e:st.error(str(e));st.stop()
        if annual.empty:
            st.info('Set at least one stage to one year for this technology to see fiscal results.')
            st.stop()

        st.subheader('Government revenue and fiscal recovery')
        st.caption('Tax receipts from company income tax (CIT) and employee income tax (PAYE), plus a signed tax-relief measure (baseline minus scenario border levies and VAT, holding company activity constant).')
        total_cit=annual['CIT (UGX)'].sum();total_paye=annual['PAYE (UGX)'].sum();relief=annual['Tax relief (UGX)'].sum()
        a,b,c=st.columns(3)
        a.metric('CIT collected',f'{currency} {display_money(total_cit):,.0f}',help='Total corporate income tax from the selected technology across both active stages.')
        b.metric('PAYE collected',f'{currency} {display_money(total_paye):,.0f}',help='Total employee income tax from the selected technology across both active stages.')
        c.metric('Tax relief',f'{currency} {display_money(relief):,.0f}',help='Total baseline minus scenario border charges and output VAT at unchanged company activity. Can be negative.')

        fig=go.Figure()
        fig.add_trace(go.Scatter(x=[settings.start_year-1]+annual['Year'].tolist(),y=[0]+display_money(annual['Cumulative fiscal contribution (UGX)']).tolist(),mode='lines+markers',name='CIT + PAYE − tax relief',line=dict(width=3,color='#087a86'),hovertemplate=money_hover()))
        fig.add_hline(y=0,line_dash='dash',line_color='#777')
        # Highlight the first recovery year after the cumulative balance has been negative.
        recovered = annual[(annual['Cumulative fiscal contribution (UGX)']>=0) &
                           (annual['Cumulative fiscal contribution (UGX)'].shift(1)<0)]
        if not recovered.empty:
            recovery_year = int(recovered.iloc[0]['Year'])
            recovery_value = float(recovered.iloc[0]['Cumulative fiscal contribution (UGX)'])
            fig.add_trace(go.Scatter(x=[recovery_year],y=[display_money(recovery_value)],mode='markers+text',
                                     text=[f'Fiscal recovery: {recovery_year}'],textposition='top left',
                                     marker=dict(size=12,color='#14803c'),name='Recovery year',hovertemplate=money_hover()))
        fig.update_layout(height=450,margin=dict(l=10,r=10,t=30,b=10),xaxis_title='Year',yaxis_title=f'Cumulative fiscal contribution ({currency})',yaxis_tickformat=',.0f')
        st.plotly_chart(fig,use_container_width=True)
        st.caption('The fiscal recovery point indicates when cumulative CIT and PAYE offset cumulative tax relief under the selected market development and incentive scenario.')

        st.subheader('Annual revenue and relief')
        view=st.selectbox('Choose result',['CIT + PAYE','CIT','PAYE','Tax relief','Cumulative fiscal contribution'],help='Choose the measure plotted by year for this technology. Cumulative fiscal contribution sums annual CIT + PAYE minus tax relief from the start year.')
        columns={'CIT + PAYE':'CIT + PAYE (UGX)','CIT':'CIT (UGX)','PAYE':'PAYE (UGX)','Tax relief':'Tax relief (UGX)','Cumulative fiscal contribution':'Fiscal contribution after relief (UGX)'}
        chart=details[['Year','Technology',columns[view]]].copy()
        if view=='Cumulative fiscal contribution':chart[columns[view]]=chart.groupby('Technology')[columns[view]].cumsum()
        chart[columns[view]]=display_money(chart[columns[view]])
        chart=chart.rename(columns={columns[view]:display_label(columns[view])})
        fig2=px.line(chart,x='Year',y=display_label(columns[view]),markers=True)
        fig2.update_traces(hovertemplate=money_hover())
        fig2.update_yaxes(tickformat=',.0f')
        fig2.update_layout(height=410,margin=dict(l=10,r=10,t=20,b=10))
        st.plotly_chart(fig2,use_container_width=True)
        summary=details.groupby(['Technology','Stage'],as_index=False)[['CIT (UGX)','PAYE (UGX)','Tax relief (UGX)','Fiscal contribution after relief (UGX)']].sum()
        monetary_cols=[c for c in summary.columns if c.endswith('(UGX)')]
        summary[monetary_cols]=display_money(summary[monetary_cols])
        summary=summary.rename(columns={c:display_label(c) for c in monetary_cols})
        st.dataframe(summary.style.format({display_label(c):'{:,.0f}' for c in monetary_cols}),hide_index=True,use_container_width=True)

        with st.expander('Calculation methodology'):
            st.markdown('**Calculation methodology:** Technology-specific business inputs define representative firms. VAT is assumed recoverable when applied; a 0% scenario removes import and output VAT. Tax relief compares border levies and output VAT at the same activity level. PAYE applies an aggregate effective rate to wages. CIT applies the selected rate to positive modelled profit before tax, without separate statutory adjustments for depreciation or loss carryforwards. Withholding is tracked separately as an advance tax. Fiscal results reflect the selected policy and market development assumptions.')


if __name__ == "__main__":
    main()
