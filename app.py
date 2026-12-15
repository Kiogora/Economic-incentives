"""Simplified illustrative fiscal model for conference discussion.

Uses direct business assumptions, never estimates extra sales or workers caused by incentives.
Tax relief is shown separately from CIT and PAYE. Not an audited replica of the XLSM.
"""
from dataclasses import dataclass
import base64
import json
import math
import pandas as pd

TECHS = ('Ethanol', 'LPG', 'Electricity', 'Biogas', 'Biomass')
TAX_NAMES = ('Import duty (%)', 'VAT (%)', 'Infrastructure levy (%)', 'Import declaration fee (%)')
DUTY_OPTIONS = (0, 10, 25, 35)
FINANCING_OPTIONS = ('Without customer financing', 'With customer financing')

REPORT_COVER_B64 = '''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'''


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


# The market policy stage is distinct from the lifecycle of individual firms.
DYN_NAMES = ('Firm lifecycle mode','Early gross entry rate (%)','Mid-stage gross entry rate (%)',
             'Early annual exit rate (%)','Mid-stage annual exit rate (%)','Graduation share of trading firms (%)',
             'Early setup (years)','Mid-stage setup (years)','Early sales ramp (years)','Mid-stage sales ramp (years)',
             'Initial selling-year sales (% of target)','Setup overhead (% of target)','Setup workforce (% of target)',
             'Early mature sales growth (%)','Mid-stage mature sales growth (%)','Incumbent upgrade (years)',
             'Early minimum annual entrants','Mid-stage minimum annual entrants')
DYN_DEFAULTS = (1,10,10,8.3,5,70,1,1,3,3,50,50,25,3.5,3.5,3,0,0)
DYN_INTEGER = (0,6,7,8,9,15,16,17)
GROWTH_REF = '[GDC (2025), State of the Sector, pp. 27–28](https://www.globaldistributorscollective.org/wp-content/uploads/2025/10/GDC-Full-SoS-Report.pdf#page=27)'
EXIT_REF = '[McKenzie & Paffhausen (2017), World Bank WPS 8236, abstract and p. 3](https://documents1.worldbank.org/curated/en/215441510078083132/pdf/WPS8236.pdf)'
UGANDA_REF = '[MIT D-Lab (2017), Scaling Improved Cookstove Companies in Uganda](https://d-lab-dev.mit.edu/resources/publications/report-uganda-scaling-improved-cookstove-companies)'

def frame(rows):
    return pd.DataFrame(rows, index=TECHS).T.astype(float)


def defaults():
    baseline = {TAX_NAMES[0]:[10]*5,TAX_NAMES[1]:[18]*5,
                TAX_NAMES[2]:[1.5]*5,TAX_NAMES[3]:[1]*5}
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
              INDUSTRY_NAMES[2]:[7]*5,INDUSTRY_NAMES[3]:[15]*5}
    tables = dict(tax_baseline=frame(baseline),tax_early=frame(early),tax_mid=frame(mid),
                  company_early=frame(early_co),company_mid=frame(mid_co),industry=frame(industry),
                  dynamics=frame({k:[v]*5 for k,v in zip(DYN_NAMES,DYN_DEFAULTS)}))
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
        if list(tab.columns)!=list(TECHS) or not tab.notna().all().all() or (tab<0).any().any() or not tab.map(math.isfinite).all().all():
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
    if 'dynamics' in tables:
        dyn=tables['dynamics']
        if list(dyn.index)!=list(DYN_NAMES) or not dyn.loc[DYN_NAMES[0]].isin([0,1]).all():
            raise ValueError('Invalid lifecycle mode.')
        for i in DYN_INTEGER:
            if not (dyn.loc[DYN_NAMES[i]]%1==0).all(): raise ValueError('Lifecycle durations and minimum entries must be integers.')
        for i in (6,7,8,9,15):
            if (dyn.loc[DYN_NAMES[i]]>10).any() or (i in (8,9,15) and (dyn.loc[DYN_NAMES[i]]<1).any()):
                raise ValueError('Setup must be 0–10 years and ramp/upgrade 1–10 years.')
    if (tables['industry'].loc[list(INDUSTRY_NAMES[2:])]>40).any().any():
        raise ValueError('Stage duration cannot exceed 40 years.')


def import_breakdown(cif, tax):
    """Chart-based import tax assumptions; withholding is not a price cost."""
    duty = cif * float(tax[TAX_NAMES[0]]) / 100
    levy = cif * float(tax[TAX_NAMES[2]]) / 100
    declaration = cif * float(tax[TAX_NAMES[3]]) / 100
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
    with irrecoverable input VAT. Import withholding is an advance income tax payment outside this model.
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
        'Tax relief (UGX)':tax_relief,
        'CIT + PAYE (UGX)':cit+paye,
        'Fiscal contribution after relief (UGX)':cit+paye-tax_relief,
    }


def simulate_static(tables, settings, technologies=None):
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




def lifecycle_profile(target, age, setup, ramp, initial, overhead, staffing, growth):
    """Annual firm economics for a new entrant, age zero in year of entry."""
    co=target.copy()
    if age<setup:
        util=0.; fixed_scale=overhead; staff_scale=staffing
    else:
        selling_age=age-setup
        util=1. if ramp==1 else initial+(1-initial)*min(1,selling_age/(ramp-1))
        fixed_scale=overhead+(1-overhead)*util
        staff_scale=staffing+(1-staffing)*util
        util*= (1+growth)**max(0,selling_age-(ramp-1))
    co[COMPANY_NAMES[3]]*=util
    co[COMPANY_NAMES[2]]*=fixed_scale
    co[COMPANY_NAMES[4]]*=staff_scale
    return co


def mix_profile(origin,target,share):
    """Upgrade an incumbent gradually; its wage bill and PAYE liability interpolate separately."""
    co=origin+(target-origin)*share
    w0=origin[COMPANY_NAMES[4]]*origin[COMPANY_NAMES[6]]
    w1=target[COMPANY_NAMES[4]]*target[COMPANY_NAMES[6]]
    wage=(1-share)*w0+share*w1
    tax=(1-share)*w0*origin[COMPANY_NAMES[7]]+share*w1*target[COMPANY_NAMES[7]]
    co[COMPANY_NAMES[6]]=wage/co[COMPANY_NAMES[4]] if co[COMPANY_NAMES[4]] else 0
    co[COMPANY_NAMES[7]]=tax/wage if wage else 0
    return co


def cohort_results(tables,settings,tech):
    d=dict(zip(DYN_NAMES,tables['dynamics'][tech])); g=lambda i:float(d[DYN_NAMES[i]])
    ind=tables['industry'][tech]; early,mid=map(int,ind[list(INDUSTRY_NAMES[2:])]); n=early+mid
    eco=tables['company_early'][tech]; mco=tables['company_mid'][tech]
    # Cohort counts are expected firm equivalents, not rounded individual businesses.
    cohorts=[]; rows=[]
    if early and ind[INDUSTRY_NAMES[0]]: cohorts.append(dict(count=float(ind[INDUSTRY_NAMES[0]]),kind='existing',born=0))
    if not early and mid and ind[INDUSTRY_NAMES[1]]: cohorts.append(dict(count=float(ind[INDUSTRY_NAMES[1]]),kind='mid_existing',born=0))
    def profile(c,y):
        kind=c['kind']; age=y-c['born']
        if kind=='existing' or kind=='mid_existing':
            co=(eco if kind=='existing' else mco).copy()
            co[COMPANY_NAMES[3]]*=(1+g(13 if kind=='existing' else 14)/100)**age
            return co,False
        if kind=='graduate':
            upgrade=int(g(15)); share=min(1,(age+1)/upgrade)
            co=mix_profile(c['origin'],mco,share)
            co[COMPANY_NAMES[3]]*=(1+g(14)/100)**max(0,age+1-upgrade)
            return co,False
        ismid=kind=='mid_new'; setup=int(g(7 if ismid else 6)); ramp=int(g(9 if ismid else 8))
        return lifecycle_profile(mco if ismid else eco,age,setup,ramp,g(10)/100,g(11)/100,g(12)/100,g(14 if ismid else 13)/100),age<setup
    for y in range(n):
        midphase=y>=early; graduates=0.
        opening=sum(c['count'] for c in cohorts)
        if midphase and y==early and early:
            # Only trading survivors graduate; the rest continue their original lifecycle.
            for c in list(cohorts):
                origin,in_setup=profile(c,y-1)
                if in_setup or origin[COMPANY_NAMES[3]]<=0: continue
                graduating=c['count']*g(5)/100
                if graduating:
                    c['count']-=graduating; graduates+=graduating
                    cohorts.append(dict(count=graduating,kind='graduate',born=y,origin=origin))
        entries=max(g(17 if midphase else 16),opening*g(2 if midphase else 1)/100)
        if entries: cohorts.append(dict(count=entries,kind='mid_new' if midphase else 'early_new',born=y))
        tax=tables['tax_mid' if midphase else 'tax_early'][tech]; baseline=tables['tax_baseline'][tech]
        results=[]; setup_count=0.; exits=0.; small=0.; scaled=0.; new_mid_stock=0.; graduated_stock=0.
        for c in cohorts:
            count=c['count']
            if count<=0:continue
            co,in_setup=profile(c,y)
            vals=calculate_company(co,tax,baseline,count,settings)
            if in_setup:
                setup_count+=count
                vals['Profit before CIT (UGX)']=-vals['Total company costs (UGX)']
            if c['kind'] in ('existing','early_new'): small+=count
            else: scaled+=count
            if c['kind']=='mid_new':new_mid_stock+=count
            if c['kind']=='graduate':graduated_stock+=count
            results.append(vals)
            # Exits occur at year end; early-origin small firms keep early risk, even in mid-stage.
            risk=g(3 if c['kind'] in ('existing','early_new') else 4)/100
            lost=count*risk; exits+=lost;c['count']-=lost
        cohorts=[c for c in cohorts if c['count']>0]
        template=calculate_company(eco,tax,baseline,0,settings)
        sums={k:sum(r[k] for r in results) for k in template}
        units=sums['Annual stove sales']; workers=sums['Workers']; wages=sums['Annual wages (UGX)']; sales=sums['Annual sales revenue (UGX)']
        for k in ('Selling price per stove (UGX)','Selling price before VAT (UGX)','Baseline selling price per stove (UGX)','Price change vs baseline (UGX/stove)','Landed cost excl. recoverable VAT (UGX/stove)','Shipping and distribution (UGX/stove)','Import cost incl. taxes (UGX/stove)'):
            sums[k]=sum(r[k]*r['Annual stove sales'] for r in results)/units if units else 0.
        sums['Average wages per worker (UGX/year)']=wages/workers if workers else 0.
        sums['Effective PAYE (%)']=100*sums['PAYE (UGX)']/wages if wages else 0.
        sums['Fixed costs as share of revenue (%)']=100*sums['Annual fixed costs (UGX)']/sales if sales else float('nan')
        rows.append({'Year':settings.start_year+y,'Technology':tech,'Stage':'Mid-stage' if midphase else 'Early stage',
                     'Number of firms':opening+entries,'Opening firms':opening,'New entrants':entries,'Exits':exits,
                     'Closing firms':sum(c['count'] for c in cohorts),'Graduating firms':graduates,'Firms in setup':setup_count,
                     'Trading firms':opening+entries-setup_count,'Early-origin small firms':small,'Mid-stage firms':scaled,
                     'Graduated incumbents':graduated_stock,'Mid-stage entrant firms':new_mid_stock,'Net firm growth (%)':100*(sum(c['count'] for c in cohorts)-opening)/opening if opening else float('nan'),**sums})
    return rows


def simulate(tables, settings, technologies=None):
    """Combine annual lifecycle and legacy steady-state scenarios without double counting."""
    validate(tables,settings)
    selected=tuple(TECHS if technologies is None else technologies)
    if not selected or len(set(selected))!=len(selected) or any(t not in TECHS for t in selected):raise ValueError('Select one or more distinct supported technologies.')
    rows=[]
    for tech in selected:
        if 'dynamics' in tables and tables['dynamics'].at[DYN_NAMES[0],tech]:
            rows.extend(cohort_results(tables,settings,tech))
        else:
            _,detail=simulate_static(tables,settings,[tech]); rows.extend(detail.to_dict('records'))
    details=pd.DataFrame(rows)
    if details.empty:return pd.DataFrame(),details
    details=details.sort_values(['Year','Technology'],key=lambda x:x.map({t:i for i,t in enumerate(TECHS)}) if x.name=='Technology' else x).reset_index(drop=True)
    annual=details.groupby('Year',as_index=False)[['CIT (UGX)','PAYE (UGX)','CIT + PAYE (UGX)','Tax relief (UGX)','Fiscal contribution after relief (UGX)']].sum()
    annual['Cumulative fiscal contribution (UGX)']=annual['Fiscal contribution after relief (UGX)'].cumsum()
    return annual,details


def transition_sensitivity(tables,settings,tech):
    """Compare graduation scenarios without changing the active scenario."""
    rows=[]
    for label,share in [('Slower graduation',30),('Central graduation',70),('Accelerated graduation',90)]:
        trial=dict(tables);trial['dynamics']=tables['dynamics'].copy();trial['dynamics'].at[DYN_NAMES[0],tech]=1;trial['dynamics'].at[DYN_NAMES[5],tech]=share
        a,d=simulate(trial,settings,[tech]); mid=d[d.Stage=='Mid-stage']
        if a.empty or mid.empty:continue
        balance=a['Cumulative fiscal contribution (UGX)'];cross=a[(balance>=0)&(balance.shift(1)<0)]
        rows.append({'Scenario':label,'Graduation share (%)':share,'Graduating firms':mid.iloc[0]['Graduating firms'],
                     'Small firms continuing':mid.iloc[0]['Opening firms']-mid.iloc[0]['Graduating firms'],
                     'New mid-stage entrants (total)':mid['New entrants'].sum(),'Closing firms':d.iloc[-1]['Closing firms'],
                     'Fiscal recovery year':str(int(cross.iloc[0]['Year'])) if not cross.empty else 'No deficit' if (balance>=0).all() else 'Not reached',
                     'Final cumulative balance (UGX)':balance.iloc[-1]})
    return pd.DataFrame(rows)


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


GEEF_FORMAT = 'GEEF clean cooking fiscal scenario'
GEEF_VERSION = 2
PROFILES = ('Baseline', 'Early stage', 'Mid-stage')


def encode_geef(tables, settings, currency, technology, financing_context, profile='Baseline'):
    """Save canonical inputs plus a numerical snapshot; no rounding or executable content."""
    validate(tables, settings)
    annual, details = simulate(tables, settings, technologies=[technology])
    snapshot = {
        'technology': technology,
        'currency_of_results': 'UGX',
        'annual': json.loads(annual.to_json(orient='records', double_precision=15)),
        'details': json.loads(details.to_json(orient='records', double_precision=15)),
        'per_firm': {stage: json.loads(pd.Series(calculate_company(tables[co][technology], tables[tax][technology], tables['tax_baseline'][technology], 1, settings)).to_json(double_precision=15))
                     for stage, co, tax in [('Early stage', 'company_early', 'tax_early'), ('Mid-stage', 'company_mid', 'tax_mid')]},
    }
    payload = {'format': GEEF_FORMAT, 'schema_version': GEEF_VERSION, 'app_version': 24,
               'settings': {'fx': settings.fx, 'cit_pct': settings.cit_pct, 'start_year': settings.start_year},
               'currency': currency, 'technology': technology, 'tax_profile': profile,
               'tables': {k: tab.to_dict() for k, tab in tables.items()},
               'financing': {stage: {t: financing_context.get((stage,t), FINANCING_OPTIONS[0]) for t in TECHS}
                             for stage in ('company_early','company_mid')},
               'results_snapshot': snapshot}
    return json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2).encode('utf-8')


def decode_geef(data):
    """Validate the entire input before replacing any session state. Recompute results."""
    if len(data) > 5_000_000:
        raise ValueError('Scenario file is too large (maximum 5 MB).')
    try:
        payload = json.loads(data)
        if not isinstance(payload, dict) or payload.get('format') != GEEF_FORMAT or payload.get('schema_version') not in (1,GEEF_VERSION):
            raise ValueError('Unsupported .geef scenario format or version.')
        def number(v):
            if type(v) not in (float,int) or not math.isfinite(v) or v < 0:
                raise ValueError('Scenario contains an invalid numeric input.')
            return float(v)
        general = payload['settings']
        fx, cit, year = (number(general[k]) for k in ('fx','cit_pct','start_year'))
        if fx < 1 or not 0 <= cit <= 50 or cit != int(cit) or not 2020 <= year <= 2100 or year != int(year):
            raise ValueError('General assumptions are outside the supported input ranges.')
        settings = Settings(fx=fx, cit_pct=cit, start_year=int(year))
        currency, technology = payload['currency'], payload['technology']
        profile = payload.get('tax_profile','Baseline')
        if currency not in ('UGX','USD') or technology not in TECHS or profile not in PROFILES:
            raise ValueError('Scenario contains an unsupported selection.')
        template = defaults()
        source = payload['tables']
        if payload['schema_version']==1 and 'dynamics' not in source:
            source=dict(source); legacy=template['dynamics'].copy(); legacy.loc[DYN_NAMES[0]]=0; source['dynamics']=legacy.to_dict()
        if set(source) != set(template):
            raise ValueError('Scenario input tables do not match this application.')
        tables = {}
        for key, tab in template.items():
            cols = source[key]
            if set(cols) != set(TECHS) or any(set(cols[t]) != set(tab.index) for t in TECHS):
                raise ValueError('Scenario input rows or technologies do not match this application.')
            tables[key] = pd.DataFrame({t: [number(cols[t][r]) for r in tab.index] for t in TECHS}, index=tab.index)
            integer_rows = INDUSTRY_NAMES if key == 'industry' else COMPANY_NAMES[3:5] if key.startswith('company_') else ()
            for row in integer_rows:
                if not (tables[key].loc[row] % 1 == 0).all():
                    raise ValueError('Firm counts, workers, sales and stage durations must be whole numbers.')
            if key.startswith('tax_'):
                for row, options in zip(TAX_NAMES, (DUTY_OPTIONS, [i/2 for i in range(37)], (0,1.5), (0,1))):
                    if not tables[key].loc[row].isin(options).all():
                        raise ValueError('Scenario contains an unsupported tax rate.')
            if key.startswith('company_'):
                if not tables[key].loc[COMPANY_NAMES[7]].isin([i/2 for i in range(51)]).all():
                    raise ValueError('Scenario contains an unsupported effective PAYE rate.')
        validate(tables, settings)
        financing = payload['financing']
        contexts = {}
        for stage in ('company_early','company_mid'):
            for t in TECHS:
                value = financing[stage][t]
                if value not in FINANCING_OPTIONS:
                    raise ValueError('Invalid financing benchmark selection.')
                contexts[(stage,t)] = value
        # Stored results are for reference only. Recompute from validated assumptions.
        return tables, settings, currency, technology, contexts, profile
    except (KeyError, TypeError, OverflowError, AttributeError, RecursionError) as e:
        raise ValueError('Invalid or incomplete .geef scenario file.') from e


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

    st.set_page_config(page_title='Economic Impact Assessment Tool',page_icon='🔥',layout='wide',initial_sidebar_state='expanded')
    st.markdown("""<style>.block-container{padding-top:2rem;max-width:1600px}
[data-testid="stMetric"]{border:1px solid #e1e5ec;border-radius:8px;padding:12px}
</style>""",unsafe_allow_html=True)
    if 'tables' not in st.session_state: st.session_state.tables=defaults()
    elif 'dynamics' not in st.session_state.tables:
        legacy=defaults()['dynamics']; legacy.loc[DYN_NAMES[0]]=0; st.session_state.tables['dynamics']=legacy
    if 'reset_no' not in st.session_state: st.session_state.reset_no=0
    if 'financing_context' not in st.session_state: st.session_state.financing_context={}
    st.title('Economic Impact Assessment of Fiscal Incentives for Clean Cooking Solutions in Uganda')
    st.caption('Interactive fiscal incentives tool · EED Advisory')
    hero_left, hero_right = st.columns([1, 2])
    with hero_left:
        st.image(base64.b64decode(REPORT_COVER_B64), use_container_width=True)
    with hero_right:
        st.markdown('This interactive tool forms part of the broader economic impact assessment of fiscal incentives for clean cooking solutions in Uganda. Explore stove affordability, company economics and fiscal recovery under alternative tax and market development scenarios.')
        with st.expander('User guide — how to use this tool', expanded=False):
            st.markdown("""Select a technology and working currency in the sidebar. Follow the five tabs in order:

1. **Market setup:** set the existing firm count, stage durations, new firm entry, setup, sales growth, exits and graduation into the mid-stage. General settings (exchange rate and CIT) are in the sidebar.
2. **Baseline tax regime:** define the reference tax rates against which the two incentive stages are assessed.
3. **Early-stage scenario:** set the incentive tax rates and the economics of a representative early-stage firm.
4. **Mid-stage scenario:** set the incentive tax rates and representative firm assumptions for the next stage.
5. **Results:** review the full fiscal and price analysis. The live results panel beside the workspace remains visible in every tab and updates automatically as inputs change. The default timeline is 7 early-stage years followed by 15 mid-stage years.

Each input has a **?** help icon with its definition and reference where available. Edits are retained when switching technologies during a session. Monetary values are displayed to zero decimal places. Use **Save scenario (.geef)** in the sidebar to save your inputs and results, and **Open scenario** to resume later. Opening a file replaces the current scenario across all technologies. The **Reset all inputs** button restores defaults.

**Interpretation:** fiscal contribution = CIT + PAYE − illustrative tax relief. Baseline comparisons hold company activity constant and change only the selected tax rates.""")
        with st.expander('References and assumptions used in this tool', expanded=False):
            st.markdown('**Statutory and administrative references** — tariff schedules, tax rates and eligibility provisions.')
            st.markdown('\n'.join('- ' + REFERENCES[k] for k in ('cet','bands','vat','levies','levies_update','cit','paye','customs')))
            st.markdown('Import withholding is a creditable advance income tax payment and is outside the scope of the incentive inputs. ' + REFERENCES['wht'])
            st.markdown('**Business benchmarks** — last-mile distribution and enterprise cost structures.')
            st.markdown('\n'.join('- ' + REFERENCES[k] for k in ('overhead','margin')))
            st.markdown('**Enterprise growth and survival**\n- '+GROWTH_REF+'\n- '+EXIT_REF+'\n- '+UGANDA_REF)
            st.markdown('**Scenario assumptions:** CIF values, shipping shares, sales, employment, wages, firm counts and stage durations can be tailored to each technology and market development stage. This tool is a subset of the draft report and is intended for interactive scenario testing. Reference exchange rate: 4,330 UGX/USD (14 December 2026). Effective PAYE represents the share of the aggregate wage bill collected as income tax.')
    with st.sidebar:
        st.header('Scenario file')
        uploaded = st.file_uploader('Open a saved scenario (.geef)', type=['geef'], key='geef_upload', help='Select a scenario saved by this tool. Opening it replaces the current inputs across all technologies.')
        if st.button('Open scenario', disabled=uploaded is None, use_container_width=True):
            try:
                tables, saved_settings, saved_currency, saved_tech, contexts, saved_profile = decode_geef(uploaded.getvalue())
            except (ValueError, UnicodeError) as e:
                st.error(f'Unable to open scenario: {e}')
            else:
                st.session_state.tables = tables
                st.session_state.financing_context = contexts
                st.session_state.reset_no += 1
                st.session_state.scenario_defaults = {'currency':saved_currency,'fx':saved_settings.fx,'cit':int(saved_settings.cit_pct),'year':saved_settings.start_year,'technology':saved_tech,'profile':saved_profile}
                st.success('Scenario opened. Inputs and results have been restored.')
        seed = st.session_state.get('scenario_defaults', {})
        save_slot = st.container()
        st.caption('Save and reopen all technology assumptions and the current results.')
        st.divider()
        st.header('Analysis scope')
        technology=st.selectbox('Clean cooking technology',TECHS,index=TECHS.index(seed.get('technology',TECHS[0])),key=f'technology-{st.session_state.reset_no}',help='Choose the technology to edit and analyse. Switching preserves each technology’s assumptions and updates all displayed results.')
        st.divider()
        st.header('General assumptions')
        currency=st.selectbox('Working currency', ['UGX','USD'],index=['UGX','USD'].index(seed.get('currency','UGX')),key=f'currency-{st.session_state.reset_no}',help='Display and enter all monetary amounts in UGX or USD. Switching currencies converts values at the exchange rate below without changing stored assumptions. All monetary amounts are displayed to zero decimal places.')
        fx=st.number_input('Exchange rate (UGX per USD)',value=seed.get('fx',Settings().fx),min_value=1.0,step=25.0,key=f'fx-{st.session_state.reset_no}',help=sourced_help('Ugandan shillings per US dollar. Converts monetary inputs and results between USD and UGX. CIF and fixed costs are stored in USD; wages are stored in UGX.', 'Reference exchange rate: 4,330 UGX/USD, 14 December 2026. Editable for alternative exchange-rate scenarios.'))
        cit=st.selectbox('Corporate income tax (CIT, %)',list(range(51)),index=seed.get('cit',30),format_func=lambda x:f'{x}%',key=f'cit-{st.session_state.reset_no}',help=sourced_help('Corporate income tax applied to positive modelled profit before CIT. Calculated before separate statutory deductions and loss adjustments.', 'URA publishes a standard company rate of 30%; other selectable rates are policy scenarios.', 'cit'))
        year=st.number_input('First year',min_value=2020,max_value=2100,value=seed.get('year',2027),key=f'year-{st.session_state.reset_no}',help=sourced_help('Calendar year in which the first active stage begins. Stage durations determine the remaining simulation years.', 'Default scenario commencement year: 2027.'))
        st.divider()
        if st.button('Reset all inputs',use_container_width=True,help='Restore the default assumptions for every technology and the general settings. This discards unsaved edits.'):
            st.session_state.tables=defaults();st.session_state.financing_context={};st.session_state.scenario_defaults={};st.session_state.reset_no+=1;st.rerun()
        st.caption('General assumptions apply to all technologies. Technology-specific assumptions remain independent.')
    settings=Settings(fx=fx,cit_pct=cit,start_year=int(year))

    def display_money(value):
        return convert(value,'UGX',currency,fx)

    def display_label(label):
        return money_label(label,currency)

    def money_hover():
        return f'{currency} %{{y:,.0f}}<extra>%{{fullData.name}}</extra>'

    HELP={
        INDUSTRY_NAMES[0]:'Existing firms at simulation start in lifecycle mode (enter UNACC count where available); constant-firm mode uses this count every early-stage year.',
        INDUSTRY_NAMES[1]:'Initial mid-stage incumbents if early-stage duration is zero in lifecycle mode; otherwise the constant annual mid-stage count in legacy mode.',
        INDUSTRY_NAMES[2]:'Number of consecutive years under early-stage assumptions. Select 0 to skip this stage.',
        INDUSTRY_NAMES[3]:'Number of consecutive years following the early stage under mid-stage assumptions. Select 0 to skip this stage.',
        TAX_NAMES[0]:'Customs duty as a percentage of imported product value (CIF). It increases the cost base and the import VAT base. Choose the tariff band applicable to the scenario.',
        TAX_NAMES[1]:'VAT applied to CIF plus duty and levies at import, and to the selling price before VAT at retail. Import VAT is assumed recoverable. 0% removes both import and output VAT; it is not an exemption with unrecoverable input VAT.',
        TAX_NAMES[2]:'Infrastructure levy on CIF. Select 1.5% to include it or 0% to remove it; it also enters the import VAT base.',
        TAX_NAMES[3]:'Import declaration fee on CIF. Select 1% to include it or 0% to remove it; it also enters the import VAT base.',
        COMPANY_NAMES[0]:'Imported stove or imported component cost per finished stove, including cost, insurance and freight to the import point (CIF), before border taxes. Enter in the selected working currency; internally stored in USD using the exchange rate.',
        COMPANY_NAMES[1]:'Post-import shipping and distribution as a percentage of landed cost (CIF + customs duty + infrastructure levy + import declaration fee, excluding recoverable VAT and advance withholding tax). Recalculates for every tax scenario. CIF already includes freight to the import point.',
        COMPANY_NAMES[2]:'Annual non-wage overheads (e.g. rent, utilities, office supplies and administration excluding salaries), excluding costs already entered elsewhere. Default budgets target 10% of pre-VAT revenue in the early stage and 5% in the mid-stage. Enter an absolute annual amount per firm; it stays fixed when other assumptions change. Stored in USD.',
        COMPANY_NAMES[3]:'Number of finished stoves sold by one firm each year. Used to calculate revenue and spread annual fixed costs and wages across stoves. Sales volumes can be varied to explore alternative market growth pathways.',
        COMPANY_NAMES[4]:'Combined number of direct and indirect workers per representative firm. Count each worker once; all are included in the modelled wage bill.',
        COMPANY_NAMES[5]:'Target gross profit margin used in the scenario pricing formula: pre-VAT price = total modelled cost ÷ (1 − margin), with wages and fixed overheads included in modelled cost. GDC KPI 5 uses product cost (COGS); select a benchmark-informed target for the pricing scenario.',
        COMPANY_NAMES[6]:'Average annual gross wage per worker, before PAYE, in the selected working currency; internally stored in UGX. Applies to all workers in this stage; total wage bill = workers × average wage.',
        COMPANY_NAMES[7]:'Effective PAYE is the fraction of the total gross wage bill paid to government as employee income tax. Assuming formal wages are taxed at 25% and informal wages at 0%, 0% means fully informal, 12.5% means half the wage bill is formal, and 25% means fully formal. This is an aggregate wage-bill rate for fiscal scenario analysis. During firm upgrade and across cohorts, PAYE is weighted by the modelled wage bill.',
    }


    # Explicit provenance for every editable market, tax and company assumption.
    PROVENANCE = {
        INDUSTRY_NAMES[0]: ('Early-stage market scale assumption.', ()),
        INDUSTRY_NAMES[1]: ('Mid-stage market scale assumption.', ()),
        INDUSTRY_NAMES[2]: ('Default policy scenario: 7 years.', ()),
        INDUSTRY_NAMES[3]: ('Default policy scenario: 15 years.', ()),
        TAX_NAMES[0]: ('EAC CET bands: 0%, 10%, 25% and 35%. The default scenario uses 10%; the applicable tariff depends on HS classification, origin and exemptions.', ('bands','cet')),
        TAX_NAMES[1]: ('URA standard rate: 18%. The early- and mid-stage scenarios use 0% and 9% respectively, with VAT compounding on the selected border charges.', ('vat',)),
        TAX_NAMES[2]: ('General 1.5% rate under the 2025 amendment, subject to exemptions and subsequent amendments. Apply the rate or relief relevant to the appliance scenario.', ('levies','levies_update')),
        TAX_NAMES[3]: ('General 1% fee under the 2025 amendment, subject to exemptions and subsequent amendments. Apply the rate or relief relevant to the appliance scenario.', ('levies','levies_update')),
        COMPANY_NAMES[0]: ('Technology-specific CIF cost assumptions. See URA customs valuation guidance for the cost base.', ('customs',)),
        COMPANY_NAMES[1]: ('Technology-specific distribution cost shares calibrated to the initial landed-cost assumptions.', ()),
        COMPANY_NAMES[2]: ('GDC/Hystra best-practice overhead ranges: 10–25% for fast-growing and 5–10% for stable distributors. The model adopts the lower ends as non-wage overhead targets, accounting for wages separately.', ('overhead',)),
        COMPANY_NAMES[3]: ('Technology- and stage-specific annual sales scenario.', ()),
        COMPANY_NAMES[4]: ('Technology- and stage-specific employment scenario. All workers enter the wage bill.', ()),
        COMPANY_NAMES[5]: ('GDC/Hystra KPI 5 for durable goods: without financing, 25–35% is good and above 35% is best practice; with financing, 35–50% is good and above 50% is best practice. The 40% default is informed by these ranges.', ('margin',)),
        COMPANY_NAMES[6]: ('Default average wage: UGX 3,120,000/year. Adjust by technology and market stage to reflect the workforce wage profile.', ('paye',)),
        COMPANY_NAMES[7]: ('Effective PAYE combines workforce formalisation and average tax incidence across the wage bill. Select a rate suited to the wage profile; the URA schedule provides individual income tax thresholds and bands.', ('paye',)),
    }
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
        elif row==TAX_NAMES[3]: options=[0.,1.]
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

    st.divider()
    st.header(f'{technology} | Scenario workspace')
    st.caption(f'Working currency: {currency} · First year: {settings.start_year} · Corporate income tax: {settings.cit_pct:g}%')
    st.caption('Steps 1–4: scenario inputs  |  Step 5: detailed results  |  Live results update alongside every step')
    workspace_col, live_col = st.columns([3, 2])
    market_tab, baseline_tab, early_tab, mid_tab, results_tab = workspace_col.tabs([
        '1. Market setup', '2. Baseline taxes', '3. Early stage', '4. Mid-stage', '5. Results'])

    with market_tab:
        st.subheader('1. Market setup')
        st.caption('Define the timing of the policy stages and how firms enter, establish operations, grow and transition between them.')
        dy=st.session_state.tables['dynamics']
        def dyn_input(i,host=st):
            name=DYN_NAMES[i]; raw=float(dy.at[name,technology]); key=f'dyn-{st.session_state.reset_no}-{technology}-{i}'
            help_text={
                0:'Cohort mode models new entrants, setup, sales ramp, exits and graduation. Constant-firm mode reproduces the original fixed annual firm counts and volumes.',
                1:'Gross annual entries as a percentage of opening firms; exits are calculated separately. Editable market development scenario.',
                2:'Gross annual entries as a percentage of opening firms in the mid-stage. Includes both small and scaled businesses in the reference count.',
                3:'Annual exit risk for early-origin small firms, including those continuing as small firms in the mid-stage. 8.3% is an annualised scenario informed by the World Bank small-firm evidence. '+EXIT_REF,
                4:'Annual exit risk for graduated firms and mid-stage entrants. 5% is a scenario reflecting lower long-horizon closure rates discussed by the World Bank. '+EXIT_REF,
                5:'Share of surviving trading firms that start upgrading at the policy transition. Others continue at early-stage economics under mid-stage taxes. Policy scenario; setup firms do not graduate.',
                6:'Full years with no stove sales after entry in the early stage. Setup costs and wages still accrue. Adjustable scenario informed by enterprise development pathways. '+UGANDA_REF,
                7:'Full years with no stove sales for new mid-stage entrants. Existing graduates do not restart from zero. '+UGANDA_REF,
                8:'Number of selling years from initial sales to target sales for early-stage entrants (1 means full target in first selling year). Scenario assumption.',
                9:'Number of selling years from initial sales to target sales for mid-stage entrants. Scenario assumption.',
                10:'First selling year as a share of the representative annual target; increases linearly until the target is reached. A one-year ramp reaches 100% immediately.',
                11:'Share of target annual fixed overhead paid during setup; rises with utilisation to 100% at target sales.',
                12:'Share of target staffing during setup; rises with utilisation to 100% at target sales. PAYE is based on actual modelled wages.',
                13:'Annual stove-volume growth after reaching target sales. GDC reports 7% median revenue growth over 2021–23 (about 3.4% annualised). Volume growth uses this as a scenario proxy at stable prices. '+GROWTH_REF,
                14:'Annual stove-volume growth after reaching target sales. GDC larger firms recorded 32% median revenue growth over 2021–23 (about 15% annualised). Use 3.5% as central and 15% as accelerated scenario. '+GROWTH_REF,
                15:'Years to move graduating firms from their last early-stage operating profile to the mid-stage target. Sales, overheads, workers, wages and effective PAYE phase in; mid-stage tax rates apply immediately.',
                16:'Minimum gross new entrants each early-stage year; useful when starting with zero existing firms. Actual entries are the larger of this minimum and the entry-rate calculation.',
                17:'Minimum gross new entrants each mid-stage year; useful for markets with no surviving firms.'}[i]
            if i==0:
                opts=[0,1]; fmt=lambda x:'Firm entry, setup and growth' if x else 'Constant firms (original approach)'
            elif i in (6,7,8,9,15):
                opts=list(range(0 if i in (6,7) else 1,11)); fmt=lambda x:f'{x:g} year'+('' if x==1 else 's')
            elif i in (16,17):
                dy.at[name,technology]=host.number_input(name,min_value=0,value=int(raw),step=1,key=key,help=help_text);return
            else:
                opts=sorted(set([0,2.5,3.5,5,8.3,10,12.5,15,20,25,30,40,50,60,70,75,80,90,100,raw]));fmt=lambda x:f'{x:g}%'
                if i==5:
                    fmt=lambda x:f'{x:g}%'+{30:' — slower graduation',70:' — central scenario',90:' — accelerated graduation'}.get(x,'')
                elif i in (13,14):
                    fmt=lambda x:f'{x:g}%'+{0:' — stable volume',3.5:' — benchmark-informed central',15:' — accelerated growth'}.get(x,'')
                elif i in (1,2):
                    fmt=lambda x:f'{x:g}%'+{5:' — slower entry',10:' — central scenario',20:' — accelerated entry'}.get(x,'')
            dy.at[name,technology]=host.selectbox(name,opts,index=opts.index(raw),format_func=fmt,key=key,help=help_text)
        dyn_input(0)
        lifecycle=bool(dy.at[DYN_NAMES[0],technology])
        early, mid = st.columns(2)
        with early:
            with st.container(border=True):
                st.markdown('#### Early stage — market creation')
                edit_input('industry', INDUSTRY_NAMES[0], st)
                edit_input('industry', INDUSTRY_NAMES[2], st)
                if lifecycle:
                    st.caption('Existing firms at the start of the simulation. Enter the UNACC baseline where available. New entrants undertake setup; gross entry and exit rates determine annual net growth.')
                    dyn_input(1);dyn_input(3);dyn_input(6);dyn_input(8);dyn_input(13)
        with mid:
            with st.container(border=True):
                st.markdown('#### Mid-stage — market development')
                if not lifecycle or not st.session_state.tables['industry'].at[INDUSTRY_NAMES[2],technology]:
                    edit_input('industry', INDUSTRY_NAMES[1], st)
                edit_input('industry', INDUSTRY_NAMES[3], st)
                if lifecycle:
                    dyn_input(2);dyn_input(4);dyn_input(7);dyn_input(9);dyn_input(14)
        if lifecycle:
            with st.expander('Transition and detailed setup assumptions', expanded=True):
                st.caption('At the start of the mid-stage, surviving trading firms either graduate to the larger firm profile or continue as smaller firms. New entrants follow their own setup and ramp. Expected counts can be fractional.')
                a,b=st.columns(2);dyn_input(5,a);dyn_input(15,b)
                st.markdown('Growth and survival references: '+GROWTH_REF+' · '+EXIT_REF+' · '+UGANDA_REF)
            with st.expander('Entry and setup details',expanded=False):
                a,b=st.columns(2);dyn_input(16,a);dyn_input(17,b)
                dyn_input(10);dyn_input(11);dyn_input(12)
        industry = st.session_state.tables['industry'][technology]
        early_years, mid_years = (int(industry[k]) for k in INDUSTRY_NAMES[2:])
        def period(start, duration):
            return 'Not modelled' if not duration else str(start) if duration == 1 else f'{start}–{start+duration-1}'
        a,b,c = st.columns(3)
        a.metric('Early-stage period', period(settings.start_year, early_years))
        b.metric('Mid-stage period', period(settings.start_year+early_years, mid_years))
        c.metric('Total model duration', f'{early_years+mid_years} years')
        st.caption('Next: set the baseline tax regime in step 2.')

    with baseline_tab:
        st.subheader('2. Baseline tax regime')
        st.markdown('Set the **reference tax rates** against which the early and mid-stage incentive scenarios are compared. The baseline is a comparator, not an additional stage in the timeline.')
        with st.container(border=True):
            edit_grid('tax_baseline', TAX_NAMES)
        st.caption('For each stage, the baseline retail price and tax relief are calculated using that stage’s company assumptions, with only the tax rates changed.')
        st.caption('Next: configure early-stage tax incentives and company economics in step 3.')

    def show_company_notes():
        with st.expander('Effective PAYE explained'):
            st.markdown(f"""Effective PAYE is the percentage of the **entire gross wage bill** collected as employee income tax. The model assumes 25% effective tax on formal wages and 0% on informal wages.

| Scenario | Formal share of wage bill | Effective PAYE |
|---|---:|---:|
| Fully informal | 0% | 0% |
| Semi-formal | 50% | 12.5% |
| Fully formal | 100% | 25% |

For a {currency} {display_money(312_000_000):,.0f} annual wage bill, 12.5% effective PAYE yields {currency} {display_money(39_000_000):,.0f}. A 50% formal headcount implies a 50% formal wage share only if average wages are equal. Select an effective rate reflecting the distribution of earnings and tax liability across workers. The [URA resident PAYE schedule effective 1 July 2026](https://ura.go.ug/en/changes-to-paye-return-form-following-the-income-tax-amendment-act-2026/) provides a monthly nil-rate threshold of UGX 335,000 and progressive rates above it. The aggregate effective-rate approach supports sensitivity analysis across workforce profiles.""")
        with st.expander('Gross profit margin benchmarks'):
            st.markdown('The default 40% margin falls within the best-practice range for durable-goods distributors without customer financing and the good-performance range for those offering financing. Choose the financing context and a margin for each stage. The labels reference GDC KPI 5; the simulator applies the selected margin to its full modelled cost base. Customer financing changes the benchmark classification, not loan cash flows.')
            st.table(pd.DataFrame({'Without customer financing':['0–25%','25–35%','Above 35%'],'With customer financing':['0–35%','35–50%','Above 50%']},index=['Can be improved','Good','Best practice']))
            st.markdown(REFERENCES['margin'])
        with st.expander('Fixed cost assumptions and reference'):
            st.markdown('The default non-wage overhead budgets target 10% of annual revenue in the early stage and 5% in the mid-stage. These targets draw on the lower ends of the best-practice ranges in [GDC and Hystra (2024), Benchmarking KPIs for Last Mile Distributors, KPI 19](https://www.globaldistributorscollective.org/wp-content/uploads/2024/12/GDC-Benchmarking-Report-V3.pdf#page=57). Wages are accounted for separately in the model to avoid double counting. The absolute budgets are calibrated at the default company and tax assumptions and do not automatically vary with revenue or tax changes.')


    def edit_stage(company_key, tax_key, stage_title, step, purpose):
        st.subheader(f'{step}. {stage_title} scenario')
        st.caption(purpose + ' All company inputs describe the annual target economics of one established representative firm. In lifecycle mode the model phases in new and upgrading firms against these targets.')
        with st.container(border=True):
            st.markdown('#### A. Fiscal incentives')
            st.caption('Set the taxes and levies applicable in this stage. Select zero to remove a tax.')
            edit_grid(tax_key, TAX_NAMES)
        with st.container(border=True):
            st.markdown('#### B. Company costs')
            edit_grid(company_key, COMPANY_NAMES[:2])
            edit_input(company_key, COMPANY_NAMES[2], st)
        with st.container(border=True):
            st.markdown('#### C. Sales and employment')
            edit_grid(company_key, COMPANY_NAMES[3:5])
            edit_grid(company_key, [COMPANY_NAMES[6], COMPANY_NAMES[7]])
        with st.container(border=True):
            st.markdown('#### D. Pricing and profitability')
            context_key=(company_key, technology)
            context=st.session_state.financing_context.get(context_key, FINANCING_OPTIONS[0])
            financing_col, margin_col = st.columns(2)
            st.session_state.financing_context[context_key]=financing_col.selectbox('Customer financing (margin benchmark)',FINANCING_OPTIONS,index=FINANCING_OPTIONS.index(context),key=f'financing-{st.session_state.reset_no}-{company_key}-{technology}',help=sourced_help('Select whether the firm offers customer credit or instalment financing. This changes the GDC benchmark labels for the margin dropdown; the chosen margin drives pricing.', 'GDC KPI 5 differentiates benchmarks by customer financing. Financing cash flows are outside this pricing model.', 'margin'))
            edit_input(company_key, COMPANY_NAMES[5], margin_col)
        values=calculate_company(st.session_state.tables[company_key][technology],st.session_state.tables[tax_key][technology],st.session_state.tables['tax_baseline'][technology],1,settings)
        ratio=values['Fixed costs as share of revenue (%)']
        ratio_text=f'{ratio:.1f}%' if pd.notna(ratio) else 'N/A (no sales revenue)'
        st.caption(f'Annual non-wage fixed costs as a share of pre-VAT revenue: **{ratio_text}** (default calibration target: {FIXED_COST_TARGETS[company_key]:.0%}).')
        st.markdown('#### Established firm preview')
        price=values['Selling price per stove (UGX)']
        change=values['Price change vs baseline (UGX/stove)']
        a,b,c=st.columns(3)
        a.metric('Retail price / stove', f'{currency} {display_money(price):,.0f}')
        b.metric('Price change vs baseline / stove', f'{currency} {display_money(change):+,.0f}', help='Scenario retail price minus reference retail price, with this stage’s company assumptions.')
        c.metric('Annual CIT + PAYE / firm', f'{currency} {display_money(values["CIT + PAYE (UGX)"]):,.0f}')
        show_company_notes()

    with early_tab:
        edit_stage('company_early', 'tax_early', 'Early-stage', 3, 'Market creation and affordability.')
        st.caption('Next: configure the mid-stage scenario in step 4.')
    with mid_tab:
        edit_stage('company_mid', 'tax_mid', 'Mid-stage', 4, 'Market development and expansion.')
        st.caption('Next: review comparative prices and fiscal recovery in step 5.')

    try:
        annual, details = simulate(st.session_state.tables, settings, technologies=[technology])
    except (ValueError, OverflowError) as e:
        st.error(str(e)); st.stop()
    recovered = annual[(annual['Cumulative fiscal contribution (UGX)']>=0) & (annual['Cumulative fiscal contribution (UGX)'].shift(1)<0)] if not annual.empty else annual
    early_values = calculate_company(st.session_state.tables['company_early'][technology],st.session_state.tables['tax_early'][technology],st.session_state.tables['tax_baseline'][technology],1,settings)
    mid_values = calculate_company(st.session_state.tables['company_mid'][technology],st.session_state.tables['tax_mid'][technology],st.session_state.tables['tax_baseline'][technology],1,settings)
    if annual.empty:
        recovery_label='Not modelled'
    elif not recovered.empty:
        recovery_label=str(int(recovered.iloc[0]['Year']))
    elif (annual['Cumulative fiscal contribution (UGX)']>=0).all():
        recovery_label='No fiscal deficit'
    else:
        recovery_label='Not reached'

    def recovery_chart(height=450):
        fig=go.Figure()
        fig.add_trace(go.Scatter(x=[settings.start_year-1]+annual['Year'].tolist(),y=[0]+display_money(annual['Cumulative fiscal contribution (UGX)']).tolist(),mode='lines+markers',name='CIT + PAYE − tax relief',line=dict(width=3,color='#087a86'),hovertemplate=money_hover()))
        fig.add_hline(y=0,line_dash='dash',line_color='#777')
        # Highlight the first recovery year after the cumulative balance has been negative.
        if not recovered.empty:
            recovery_year = int(recovered.iloc[0]['Year'])
            recovery_value = float(recovered.iloc[0]['Cumulative fiscal contribution (UGX)'])
            fig.add_trace(go.Scatter(x=[recovery_year],y=[display_money(recovery_value)],mode='markers+text',
                                     text=[f'Fiscal recovery: {recovery_year}'],textposition='top left',
                                     marker=dict(size=12,color='#14803c'),name='Recovery year',hovertemplate=money_hover()))
        if early_years and mid_years:
            boundary=settings.start_year+early_years-0.5
            fig.add_vline(x=boundary,line_dash='dot',line_color='#888')
            fig.add_annotation(x=boundary,y=1,yref='paper',text='Mid-stage begins',showarrow=False,xanchor='left',yanchor='bottom')
        fig.update_layout(height=height,margin=dict(l=10,r=10,t=30,b=10),xaxis_title='Year',yaxis_title=f'Cumulative fiscal contribution ({currency})' if height >= 400 else f'{currency}',yaxis_tickformat=',.0f')
        if height < 400:
            fig.update_layout(showlegend=False, margin=dict(l=5,r=5,t=35,b=5))
        return fig

    # Populate the right-hand panel after all input widgets have been processed.
    with live_col:
        with st.container(border=True):
            st.subheader('Live results — ' + technology)
            st.caption('Updates as you edit any of steps 1–4. Price metrics refer to established representative firms; fiscal results include entry, setup and growth when selected.')
            for label, values, duration in [('Early-stage price / stove',early_values,early_years),('Mid-stage price / stove',mid_values,mid_years)]:
                base=values['Baseline selling price per stove (UGX)']
                price=values['Selling price per stove (UGX)']
                delta=f'{100*(price-base)/base:+.1f}% vs baseline' if base else None
                st.metric(label,f'{currency} {display_money(price):,.0f}' if duration else 'Not modelled',delta=delta if duration else None,delta_color='inverse')
            st.metric('Fiscal recovery year',recovery_label,help='First year cumulative CIT and PAYE offset cumulative tax relief after a deficit.')
            if annual.empty:
                st.info('Set at least one stage to one year in Market setup to see fiscal results.')
            else:
                st.caption(f'Simulation period: {int(annual.iloc[0]["Year"])}–{int(annual.iloc[-1]["Year"])}')
                st.metric('Cumulative net fiscal contribution',f'{currency} {display_money(annual.iloc[-1]["Cumulative fiscal contribution (UGX)"]):,.0f}')
                st.markdown('**Fiscal recovery trajectory**')
                st.plotly_chart(recovery_chart(330),use_container_width=True,key='live_recovery_chart')
                st.caption('Cumulative CIT + PAYE minus tax relief. The dotted vertical line marks the start of the mid-stage when both stages are active.')
            if not annual.empty and lifecycle:
                end=details.iloc[-1]
                st.metric('Firms at end of simulation',f'{end["Closing firms"]:,.1f}')
                st.metric('Annual stove sales in final year',f'{end["Annual stove sales"]:,.0f}')
                st.caption('Firm counts are expected firm equivalents. See Firm entry and transition in step 5.')
            st.caption('Open step 5 for detailed revenue, company economics and import-duty sensitivity.')

    with results_tab:
        st.subheader('5. Results — ' + technology)
        st.caption('Review affordability per stove and fiscal outcomes for the selected technology. All results reflect the inputs in steps 1–4.')
        with st.container(border=True):
            st.markdown('#### Key results')
            a,b,c=st.columns(3)
            for col,label,values,duration in [(a,'Early-stage price / stove',early_values,early_years),(b,'Mid-stage price / stove',mid_values,mid_years)]:
                base=values['Baseline selling price per stove (UGX)']
                price=values['Selling price per stove (UGX)']
                delta=f'{100*(price-base)/base:+.1f}% vs baseline' if base else None
                col.metric(label,f'{currency} {display_money(price):,.0f}' if duration else 'Not modelled',delta=delta if duration else None,delta_color='inverse',help='Retail price including VAT, per stove. The baseline uses the same company inputs and reference taxes.')
            c.metric('Fiscal recovery year',recovery_label,help='First year the cumulative contribution becomes non-negative after a deficit. If no deficit occurs, no recovery period is required.')
            if not annual.empty:
                st.caption(f'Simulation period: {int(annual.iloc[0]["Year"])}–{int(annual.iloc[-1]["Year"])} · Cumulative net fiscal contribution: **{currency} {display_money(annual.iloc[-1]["Cumulative fiscal contribution (UGX)"]):,.0f}**')
        fiscal_tab, price_tab, sensitivity_tab, lifecycle_tab=st.tabs(['Fiscal recovery','Stove prices & company economics','Import duty sensitivity','Firm entry and transition'])
        with fiscal_tab:
            if annual.empty:
                st.info('Set at least one stage to one year in Market setup to see fiscal results.')
            else:
                st.markdown('#### Government revenue and fiscal recovery')
                st.caption('Tax receipts from company income tax (CIT) and employee income tax (PAYE), plus a signed tax-relief measure (baseline minus scenario border levies and VAT, holding company activity constant).')
                total_cit=annual['CIT (UGX)'].sum();total_paye=annual['PAYE (UGX)'].sum();relief=annual['Tax relief (UGX)'].sum()
                a,b,c=st.columns(3)
                a.metric('CIT collected',f'{currency} {display_money(total_cit):,.0f}',help='Total corporate income tax from the selected technology across both active stages.')
                b.metric('PAYE collected',f'{currency} {display_money(total_paye):,.0f}',help='Total employee income tax from the selected technology across both active stages.')
                c.metric('Tax relief',f'{currency} {display_money(relief):,.0f}',help='Total baseline minus scenario border charges and output VAT at unchanged company activity. Can be negative.')

                st.plotly_chart(recovery_chart(),use_container_width=True,key='detailed_recovery_chart')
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

        with price_tab:
            st.markdown('#### Representative firm: early and mid-stage comparison')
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
            }
            out={}
            for stage,key,tax_key in [('Early stage','company_early','tax_early'),('Mid-stage','company_mid','tax_mid')]:
                vals=calculate_company(st.session_state.tables[key][technology],st.session_state.tables[tax_key][technology],st.session_state.tables['tax_baseline'][technology],1,settings)
                out[stage]={display_label(label):f'{display_money(vals[source]):,.0f}' for label,source in output_rows.items()}
                ratio=vals['Fixed costs as share of revenue (%)']
                out[stage]['Fixed costs as share of pre-VAT revenue (%)']=f'{ratio:.1f}%' if pd.notna(ratio) else 'N/A'
            st.dataframe(pd.DataFrame(out),use_container_width=True)
            st.caption('Per representative firm, per year. Retail price includes output VAT; import VAT is assumed recoverable. Distribution is calculated on landed cost excluding recoverable VAT. Baseline uses the same company assumptions, changing only taxes.')

        with sensitivity_tab:
            st.subheader('Stove price sensitivity to import duty')
            st.caption('Compare all four duty bands while holding the selected stage’s other tax rates and company assumptions constant. The selected duty band in each scenario drives the fiscal results.')
            profile=st.selectbox('Tax profile', PROFILES, index=PROFILES.index(seed.get('profile','Baseline')), key=f'profile-{st.session_state.reset_no}',help='Choose which stage’s tax rates and representative firm inputs are used in the four duty sensitivity cases. Baseline uses early-stage company inputs.')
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

        with lifecycle_tab:
            st.subheader('Firm entry, establishment and transition')
            if not lifecycle or annual.empty:
                st.info('Select Firm entry, setup and growth in Market setup and set a non-zero stage duration to see the lifecycle results.')
            else:
                transition=details.loc[details['Stage']=='Mid-stage']
                if not transition.empty and early_years:
                    t=transition.iloc[0];a,b,c=st.columns(3)
                    a.metric('Graduating incumbents',f'{t["Graduating firms"]:,.1f}')
                    b.metric('Small firms continuing',f'{t["Opening firms"]-t["Graduating firms"]:,.1f}')
                    c.metric('New entrants in first mid-stage year',f'{t["New entrants"]:,.1f}')
                st.caption('Setup and trading firms are counted before year-end exits. The closing stock becomes next year’s opening stock; graduation reclassifies firms without increasing their number.')
                fig=go.Figure()
                for col,color in [('Trading firms','#305f83'),('Firms in setup','#e2a84e')]:
                    fig.add_bar(x=details['Year'],y=details[col],name=col,marker_color=color)
                fig.add_scatter(x=details['Year'],y=details['Closing firms'],name='Closing firm stock',mode='lines+markers',line=dict(color='#087a86'))
                fig.update_layout(barmode='stack',height=340,margin=dict(l=10,r=10,t=15,b=10),yaxis_title='Expected firms',xaxis_title='Year')
                st.plotly_chart(fig,use_container_width=True,key='firm_lifecycle')
                chart=details[['Year','Annual stove sales','Graduated incumbents','Mid-stage entrant firms','Early-origin small firms']].copy()
                fig=px.line(chart,x='Year',y='Annual stove sales',markers=True);fig.update_layout(height=300,margin=dict(l=10,r=10,t=15,b=10),yaxis_tickformat=',.0f')
                st.plotly_chart(fig,use_container_width=True,key='sales_lifecycle')
                cols=['Year','Stage','Opening firms','New entrants','Graduating firms','Firms in setup','Trading firms','Early-origin small firms','Graduated incumbents','Mid-stage entrant firms','Exits','Closing firms','Net firm growth (%)','Annual stove sales','Workers','Effective PAYE (%)','Selling price per stove (UGX)']
                flow=details[cols].copy();flow['Selling price per stove (UGX)']=display_money(flow['Selling price per stove (UGX)']).where(flow['Annual stove sales']>0)
                flow=flow.rename(columns={'Selling price per stove (UGX)':f'Average retail price ({currency}/stove)'})
                formats={k:'{:,.1f}' for k in cols[2:-1]};formats['Annual stove sales']='{:,.0f}';formats[f'Average retail price ({currency}/stove)']='{:,.0f}'
                st.dataframe(flow.style.format(formats,na_rep='—'),hide_index=True,use_container_width=True)
                st.caption('Annual market prices are sales-weighted across trading cohorts. PAYE is wage-bill-weighted. Growth after maturity increases volumes at the selected annual rate while target staffing and fixed overheads stay constant. No demand cap is applied; choose growth assumptions consistent with the addressable market.')
                if early_years and mid_years:
                    with st.expander('Compare transition scenarios (30%, 70%, 90% graduation)'):
                        run=st.selectbox('Transition sensitivity',['Off','Compare scenarios'],help='Compare alternative graduation shares without overwriting the active scenario. All other assumptions remain fixed.')
                        if run=='Compare scenarios':
                            comparison=transition_sensitivity(st.session_state.tables,settings,technology)
                            comparison['Final cumulative balance (UGX)']=display_money(comparison['Final cumulative balance (UGX)'])
                            comparison=comparison.rename(columns={'Final cumulative balance (UGX)':f'Final cumulative balance ({currency})'})
                            st.dataframe(comparison.style.format({**{k:'{:,.1f}' for k in ['Graduating firms','Small firms continuing','New mid-stage entrants (total)','Closing firms']},f'Final cumulative balance ({currency})':'{:,.0f}'}),hide_index=True,use_container_width=True)
                            st.caption('Illustrative graduation scenarios, not predicted transition rates. Gross entry and exit rates and company targets remain as selected in the active scenario.')
        with st.expander('Calculation methodology'):
            st.markdown('**Calculation methodology:** Technology-specific business inputs define established firm targets. Lifecycle mode applies gross entry rates to opening stocks, tracks setup and sales ramp by cohort, phases in graduated incumbents and deducts expected exits at year-end. During setup, firms incur selected overhead and staffing shares, generate no stove sales and pay no CIT; any PAYE on wages still applies. Setup losses are not carried forward. Smaller firms continuing into the mid-stage retain their early business profile under mid-stage taxes. Baseline comparisons use identical firm trajectories and activity, changing only tax rates. VAT is assumed recoverable when applied; a 0% scenario removes import and output VAT. Tax relief compares border levies and output VAT at the same activity level. PAYE applies an aggregate effective rate to wages. CIT applies the selected rate to positive modelled profit before tax, without separate statutory adjustments for depreciation or loss carryforwards. Import withholding is excluded from the scenario inputs and fiscal results because it is a creditable advance payment against income tax rather than an additional final tax liability. Fiscal results reflect the selected policy and market development assumptions.')

    with save_slot:
        try:
            scenario_bytes = encode_geef(st.session_state.tables, settings, currency, technology, st.session_state.financing_context, profile)
            st.download_button('Save scenario (.geef)', data=scenario_bytes,
                               file_name=f'Uganda_clean_cooking_{technology.lower()}_scenario.geef',
                               mime='application/octet-stream', use_container_width=True,
                               help='Save editable inputs for all five technologies, general settings, financing selections and a snapshot of the selected technology’s results.')
        except (ValueError, OverflowError) as e:
            st.error(f'Unable to save scenario: {e}')


if __name__ == "__main__":
    main()
