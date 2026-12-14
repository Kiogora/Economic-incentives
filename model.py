"""Simplified illustrative fiscal model for conference discussion.

Uses direct business assumptions, never estimates extra sales or workers caused by incentives.
Tax relief is shown separately from CIT and PAYE. Not an audited replica of the XLSM.
"""
from dataclasses import dataclass
import pandas as pd

TECHS = ('Ethanol', 'LPG', 'Electricity', 'Biogas', 'Biomass')
TAX_NAMES = ('Import duty (%)', 'VAT (%)', 'Infrastructure levy (%)', 'Withholding tax (%)', 'Import declaration fee (%)')
DUTY_OPTIONS = (0, 10, 25, 35)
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
