"""Single-technology clean cooking fiscal incentives simulator."""
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from model import TECHS,TAX_NAMES,COMPANY_NAMES,INDUSTRY_NAMES,Settings,defaults,simulate,calculate_company,DUTY_OPTIONS,import_breakdown

st.set_page_config(page_title='Clean Cooking Tax Incentives',page_icon='🔥',layout='wide',initial_sidebar_state='expanded')
st.markdown("""<style>.block-container{padding-top:2rem;max-width:1150px}
[data-testid="stMetric"]{border:1px solid #e1e5ec;border-radius:8px;padding:12px}
</style>""",unsafe_allow_html=True)
if 'tables' not in st.session_state: st.session_state.tables=defaults()
if 'reset_no' not in st.session_state: st.session_state.reset_no=0
st.title('Clean Cooking Tax Incentives Simulator')
st.caption('Uganda · EED Advisory | Technology-specific fiscal scenario analysis')
st.markdown('Explore how tax incentives affect stove prices and government revenue during the early and mid-stage development of a clean cooking market.')
with st.expander('User guide — how to use this simulator',expanded=True):
    st.markdown("""1. **Select a technology** below. All inputs, prices, charts and fiscal results will refer only to that technology. Switch technologies at any time; your edits are retained for this session.
2. **Market assumptions:** enter the number of firms and duration of each stage. In the sidebar, adjust the exchange rate, corporate income tax (CIT) and start year if needed.
3. **Tax incentives:** set a baseline (reference tax regime), then choose the early- and mid-stage duties, VAT and levies. The baseline is used to calculate price differences and illustrative tax relief at the same level of activity.
4. **Company dynamics:** enter annual sales, costs, employment, average annual wages and effective PAYE for a representative firm in each stage. The model assumes all firms within that technology and stage have these characteristics.
5. **Results:** review the per-stove retail price, duty sensitivity, annual tax receipts and cumulative fiscal contribution. Download results or save the inputs as JSON. Charts recalculate automatically as inputs change.

Hover over or tap the **?** beside an input label for its definition, unit and role in the model. Use **Reset all inputs** to restore demonstration defaults for all five technologies.

**Interpretation:** fiscal contribution = CIT + PAYE − illustrative tax relief. This is a scenario indicator, not an estimate of incremental tax revenue caused by incentives. Sales and employment growth are user inputs, not predicted effects of policy.""")
technology=st.selectbox('Select clean cooking technology',TECHS,key='selected_technology',help='Choose the technology to edit and analyse. Switching preserves each technology’s assumptions and updates all displayed results and result CSVs.')
with st.sidebar:
    st.header('General assumptions')
    fx=st.number_input('Exchange rate (UGX per USD)',value=Settings().fx,min_value=1.0,step=25.0,key=f'fx-{st.session_state.reset_no}',help='Ugandan shillings per US dollar. Converts imported product and other USD-denominated company costs into UGX. The supplied default is 4,330; wages are entered directly in UGX.')
    cit=st.selectbox('Corporate income tax (CIT, %)',list(range(51)),index=30,format_func=lambda x:f'{x}%',key=f'cit-{st.session_state.reset_no}',help='Illustrative corporate income tax rate applied to positive modelled profit before CIT. Statutory deductions and tax losses are not modelled.')
    year=st.number_input('First year',min_value=2020,max_value=2100,value=2027,key=f'year-{st.session_state.reset_no}',help='Calendar year in which the first active stage begins. Stage durations determine the remaining simulation years.')
    st.divider()
    if st.button('Reset all inputs',use_container_width=True,help='Restore the default assumptions for every technology and the general settings. This discards unsaved edits.'):
        st.session_state.tables=defaults();st.session_state.reset_no+=1;st.rerun()
    st.caption('General assumptions apply to all technologies. Technology-specific assumptions remain independent.')
settings=Settings(fx=fx,cit_pct=cit,start_year=int(year))

HELP={
    INDUSTRY_NAMES[0]:'Number of representative firms operating in each early-stage year. Multiplies company-level sales, employment, taxes and relief.',
    INDUSTRY_NAMES[1]:'Number of representative firms operating in each mid-stage year. Multiplies company-level results; independent of the early-stage count.',
    INDUSTRY_NAMES[2]:'Number of consecutive years under early-stage assumptions. Select 0 to skip this stage.',
    INDUSTRY_NAMES[3]:'Number of consecutive years following the early stage under mid-stage assumptions. Select 0 to skip this stage.',
    TAX_NAMES[0]:'Customs duty as a percentage of imported product value (CIF). It increases the cost base and the import VAT base. Options are scenario bands, not confirmed classifications.',
    TAX_NAMES[1]:'VAT applied to CIF plus duty and levies at import, and to the selling price before VAT at retail. Import VAT is assumed recoverable. 0% removes both import and output VAT; it is not an exemption with unrecoverable input VAT.',
    TAX_NAMES[2]:'Infrastructure levy on CIF. Select 1.5% to include it or 0% to remove it; it also enters the import VAT base.',
    TAX_NAMES[3]:'Legacy 6% withholding tax on CIF, shown separately as an advance tax/cash-flow item. It is not added to stove price or fiscal contribution.',
    TAX_NAMES[4]:'Import declaration fee on CIF. Select 1% to include it or 0% to remove it; it also enters the import VAT base.',
    COMPANY_NAMES[0]:'Imported stove or imported component cost per finished stove, treated as CIF for border tax calculations. Enter UGX; internally stored in USD using the exchange rate.',
    COMPANY_NAMES[1]:'Additional shipping and distribution cost per stove outside the modelled CIF value. Enter UGX; avoid counting costs already included in CIF.',
    COMPANY_NAMES[2]:'Other variable expenses per stove, excluding separately entered wages, fixed costs, shipping and import charges. Enter UGX.',
    COMPANY_NAMES[3]:'Annual fixed operating costs of one representative firm, excluding wages and per-stove costs entered separately. Enter UGX per firm per year.',
    COMPANY_NAMES[4]:'Number of finished stoves sold by one firm each year. Used to calculate revenue and spread annual fixed costs and wages across stoves. No demand response is inferred.',
    COMPANY_NAMES[5]:'Number of direct workers employed by one representative firm. Added to other workers to determine the annual wage bill.',
    COMPANY_NAMES[6]:'Number of additional workers per firm not already counted as direct workers. Both groups use the same average wage and effective PAYE.',
    COMPANY_NAMES[7]:'Target profit as a percentage of sales revenue before VAT. Price before VAT = modelled total cost ÷ (1 − margin). The cost base includes wages and fixed costs, broader than conventional accounting gross profit.',
    COMPANY_NAMES[8]:'Average annual gross wage per worker (UGX/year), before PAYE. Applies to direct and other workers in this stage; total wage bill = workers × average wage.',
    COMPANY_NAMES[9]:'Effective PAYE is the fraction of the total gross wage bill paid to government as employee income tax. Assuming formal wages are taxed at 25% and informal wages at 0%, 0% means fully informal, 12.5% means half the wage bill is formal, and 25% means fully formal. It is not a statutory PAYE bracket.',
}

def percent_label(v): return f'{v:g}%'
def paye_label(v):
    tags={0:'fully informal',12.5:'semi-formal (50% of wages formal)',25:'fully formal'}
    return f'{v:g}% — {tags[v]}' if v in tags else f'{v:g}%'

def edit_input(key,row,host):
    tab=st.session_state.tables[key]
    raw=float(tab.at[row,technology]); isusd='(USD/' in row
    label=row.replace('USD/stove','UGX/stove').replace('USD/firm','UGX/firm')
    widget_key=f'{st.session_state.reset_no}-{key}-{row}-{technology}-{fx if isusd else 0}'
    options=None; fmt=percent_label
    if row==TAX_NAMES[0]: options=list(DUTY_OPTIONS)
    elif row==TAX_NAMES[1]: options=[i/2 for i in range(37)]
    elif row==TAX_NAMES[2]: options=[0.,1.5]
    elif row==TAX_NAMES[3]: options=[0.,6.]
    elif row==TAX_NAMES[4]: options=[0.,1.]
    elif row==COMPANY_NAMES[9]: options=[i/2 for i in range(51)];fmt=paye_label
    elif row in INDUSTRY_NAMES[2:]: options=list(range(41));fmt=lambda x:f'{x} year'+('' if x==1 else 's')
    if options is not None:
        if raw not in options: options=sorted(set(options+[raw]))
        new=host.selectbox(label,options,index=options.index(raw),format_func=fmt,key=widget_key,help=HELP[row])
    elif row==COMPANY_NAMES[7]:
        new=host.number_input(label,min_value=0.,max_value=94.,value=raw,step=.5,key=widget_key,help=HELP[row])
    elif row in (*INDUSTRY_NAMES[:2],*COMPANY_NAMES[4:7]):
        new=host.number_input(label,min_value=0,value=int(raw),step=1,key=widget_key,help=HELP[row])
    else:
        new=host.number_input(label,min_value=0.,value=raw*fx if isusd else raw,step=100. if isusd else 120000.,key=widget_key,help=HELP[row],format='%.2f' if isusd else '%.0f')
    tab.at[row,technology]=new/fx if isusd else new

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
    st.caption('Defaults illustrate market growth and partial withdrawal of tax incentives. They are not forecasts or statutory rates.')
with taxes_tab:
    st.subheader(f'{technology} | Tax incentives')
    st.caption('Choose a reference tax regime and two incentive regimes. Zero switches a tax off.')
    for tab,key in zip(st.tabs(['Baseline','Early stage','Mid-stage']),['tax_baseline','tax_early','tax_mid']):
        with tab:
            edit_grid(key,[TAX_NAMES[i] for i in (0,1,2,4,3)])
    st.caption('Rates follow the supplied modelling assumptions, not an independently verified Ugandan tax schedule. Withholding is displayed separately; import VAT is assumed recoverable.')
with company_tab:
    st.subheader(f'{technology} | Company dynamics')
    st.caption('Enter inputs for one representative firm. Early and mid-stage assumptions are independent.')
    with st.expander('Effective PAYE explained'):
        st.markdown("""Effective PAYE is the percentage of the **entire gross wage bill** collected as employee income tax. The model assumes 25% effective tax on formal wages and 0% on informal wages.

| Scenario | Formal share of wage bill | Effective PAYE |
|---|---:|---:|
| Fully informal | 0% | 0% |
| Semi-formal | 50% | 12.5% |
| Fully formal | 100% | 25% |

For a UGX 312 million annual wage bill, 12.5% effective PAYE yields UGX 39 million. A 50% formal headcount implies a 50% formal wage share only if average wages are equal. These are simplified assumptions, not statutory tax brackets.""")
    for tab,key in zip(st.tabs(['Early stage','Mid-stage']),['company_early','company_mid']):
        with tab:
            st.markdown('**Unit and operating costs**')
            edit_grid(key,COMPANY_NAMES[:4])
            st.markdown('**Sales and employment**')
            edit_grid(key,COMPANY_NAMES[4:7])
            st.markdown('**Wages and profitability**')
            edit_grid(key,[COMPANY_NAMES[8],COMPANY_NAMES[9],COMPANY_NAMES[7]])

with results_tab:
    st.subheader(f'{technology} | Results')
    st.caption('All results below are for the selected technology only. Change inputs in the preceding tabs to recalculate.')
    st.markdown('**Representative firm: early and mid-stage comparison**')
    output_rows = {
        'Import cost incl. taxes (UGX/stove)': 'Import cost incl. taxes (UGX/stove)',
        'Retail price before VAT (UGX/stove)': 'Selling price before VAT (UGX)',
        'Final retail price incl. VAT (UGX/stove)': 'Selling price per stove (UGX)',
        'Baseline retail price (UGX/stove)': 'Baseline selling price per stove (UGX)',
        'Price change vs baseline (UGX/stove)': 'Price change vs baseline (UGX/stove)',
        'Total annual wages (UGX/firm)': 'Annual wages (UGX)',
        'Annual sales revenue excl. VAT (UGX/firm)': 'Annual sales revenue (UGX)',
        'Profit before CIT (UGX/firm)': 'Profit before CIT (UGX)',
        'PAYE (UGX/firm)': 'PAYE (UGX)',
        'CIT (UGX/firm)': 'CIT (UGX)',
        'Withholding tax (UGX/firm; shown only)': 'Withholding tax (UGX; shown only)',
    }
    out={}
    for stage,key,tax_key in [('Early stage','company_early','tax_early'),('Mid-stage','company_mid','tax_mid')]:
        vals=calculate_company(st.session_state.tables[key][technology],st.session_state.tables[tax_key][technology],st.session_state.tables['tax_baseline'][technology],1,settings)
        out[stage]={label:vals[source] for label,source in output_rows.items()}
    st.dataframe(pd.DataFrame(out).style.format('{:,.0f}'),use_container_width=True)
    st.caption('Per representative firm, per year. Retail price includes output VAT; import VAT is assumed recoverable. Baseline uses the same company assumptions, changing only taxes.')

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
    import_tab,retail_tab=st.tabs(['Import cost breakdown (% of CIF)','Final retail price (UGX/stove)'])
    with import_tab:
        st.plotly_chart(fig_price,use_container_width=True)
        breakdown=pd.DataFrame(import_cases,index=labels).T
        breakdown.loc['Total import cost']=breakdown.sum()
        st.dataframe(breakdown.style.format('{:.2f}%'),use_container_width=True)
    with retail_tab:
        fig_retail=go.Figure()
        pretax=[c['Selling price before VAT (UGX)'] for c in retail_cases]
        totals=[c['Selling price per stove (UGX)'] for c in retail_cases]
        fig_retail.add_bar(x=labels,y=pretax,name='Retail price before VAT',marker_color='#305f83')
        fig_retail.add_bar(x=labels,y=[t-p for t,p in zip(totals,pretax)],name='Output VAT',marker_color='#438f83')
        for x,total in zip(labels,totals):
            fig_retail.add_annotation(x=x,y=total,text=f'<b>{total:,.0f}</b>',showarrow=False,yshift=12)
        fig_retail.update_layout(barmode='stack',height=420,margin=dict(l=10,r=10,t=35,b=10),
                                yaxis=dict(title='UGX per stove',range=[0,max(1,max(totals)*1.15)]),legend=dict(orientation='h',y=-0.15))
        st.plotly_chart(fig_retail,use_container_width=True)
        st.caption('Retail price includes business costs and target gross profit margin. Import VAT is credited against output VAT; it is not added twice. Baseline profile uses early-stage company inputs.')
        price_rows=['Selling price before VAT (UGX)','Selling price per stove (UGX)','Baseline selling price per stove (UGX)','Price change vs baseline (UGX/stove)']
        st.dataframe(pd.DataFrame(retail_cases,index=labels)[price_rows].T.style.format('{:,.0f}'),use_container_width=True)

    try: annual,details=simulate(st.session_state.tables,settings,technologies=[technology])
    except (ValueError,OverflowError) as e:st.error(str(e));st.stop()
    if annual.empty:
        st.info('Set at least one stage to one year for this technology to see fiscal results.')
        scenario={'settings':settings.__dict__,'tables':{key:tab.to_dict() for key,tab in st.session_state.tables.items()}}
        st.download_button('Save all inputs JSON',json.dumps(scenario,indent=2).encode(),'clean_cooking_inputs.json',mime='application/json',help='Export all technologies’ assumptions for documentation; no JSON import is implemented.')
        st.stop()

    st.subheader('Government revenue and fiscal recovery')
    st.caption('Tax receipts from company income tax (CIT) and employee income tax (PAYE), plus a signed tax-relief measure (baseline minus scenario border levies and VAT, holding company activity constant).')
    total_cit=annual['CIT (UGX)'].sum();total_paye=annual['PAYE (UGX)'].sum();relief=annual['Tax relief (UGX)'].sum()
    a,b,c=st.columns(3)
    a.metric('CIT collected',f'UGX {total_cit:,.0f}',help='Total corporate income tax from the selected technology across both active stages.')
    b.metric('PAYE collected',f'UGX {total_paye:,.0f}',help='Total employee income tax from the selected technology across both active stages.')
    c.metric('Tax relief',f'UGX {relief:,.0f}',help='Total baseline minus scenario border charges and output VAT at unchanged company activity. Can be negative.')

    fig=go.Figure()
    fig.add_trace(go.Scatter(x=[settings.start_year-1]+annual['Year'].tolist(),y=[0]+annual['Cumulative fiscal contribution (UGX)'].tolist(),mode='lines+markers',name='CIT + PAYE − tax relief',line=dict(width=3,color='#087a86')))
    fig.add_hline(y=0,line_dash='dash',line_color='#777')
    # Highlight the first recovery year after the cumulative balance has been negative.
    recovered = annual[(annual['Cumulative fiscal contribution (UGX)']>=0) &
                       (annual['Cumulative fiscal contribution (UGX)'].shift(1)<0)]
    if not recovered.empty:
        recovery_year = int(recovered.iloc[0]['Year'])
        recovery_value = float(recovered.iloc[0]['Cumulative fiscal contribution (UGX)'])
        fig.add_trace(go.Scatter(x=[recovery_year],y=[recovery_value],mode='markers+text',
                                 text=[f'Fiscal recovery: {recovery_year}'],textposition='top left',
                                 marker=dict(size=12,color='#14803c'),name='Recovery year'))
    fig.update_layout(height=450,margin=dict(l=10,r=10,t=30,b=10),xaxis_title='Year',yaxis_title='Cumulative fiscal contribution (UGX)')
    st.plotly_chart(fig,use_container_width=True)
    st.caption('Demonstration: the negative fiscal contribution can turn positive in the mid-stage as sales and employment grow and incentives are partly withdrawn. This is not proof that the incentives caused that growth or that the policy pays for itself.')

    st.subheader('Annual revenue and relief')
    view=st.selectbox('Choose result',['CIT + PAYE','CIT','PAYE','Tax relief','Cumulative fiscal contribution'],help='Choose the measure plotted by year for this technology. Cumulative fiscal contribution sums annual CIT + PAYE minus tax relief from the start year.')
    columns={'CIT + PAYE':'CIT + PAYE (UGX)','CIT':'CIT (UGX)','PAYE':'PAYE (UGX)','Tax relief':'Tax relief (UGX)','Cumulative fiscal contribution':'Fiscal contribution after relief (UGX)'}
    chart=details[['Year','Technology',columns[view]]].copy()
    if view=='Cumulative fiscal contribution':chart[columns[view]]=chart.groupby('Technology')[columns[view]].cumsum()
    fig2=px.line(chart,x='Year',y=columns[view],markers=True)
    fig2.update_layout(height=410,margin=dict(l=10,r=10,t=20,b=10))
    st.plotly_chart(fig2,use_container_width=True)
    summary=details.groupby(['Technology','Stage'],as_index=False)[['CIT (UGX)','PAYE (UGX)','Tax relief (UGX)','Fiscal contribution after relief (UGX)']].sum()
    st.dataframe(summary.style.format({c:'{:,.0f}' for c in summary.columns if c.endswith('(UGX)')}),hide_index=True,use_container_width=True)

    st.subheader('Download data')
    a,b,c=st.columns(3)
    a.download_button('Annual totals CSV',annual.assign(Technology=technology).to_csv(index=False).encode('utf-8-sig'),f'{technology.lower()}_annual_tax_results_ugx.csv',mime='text/csv',use_container_width=True,help='Download annual fiscal totals for the selected technology only.')
    b.download_button('Detailed results CSV',details.to_csv(index=False).encode('utf-8-sig'),f'{technology.lower()}_detailed_tax_results_ugx.csv',mime='text/csv',use_container_width=True,help='Download annual company and fiscal calculations for the selected technology only.')
    scenario={'settings':settings.__dict__,'tables':{key:tab.to_dict() for key,tab in st.session_state.tables.items()}}
    c.download_button('Save all inputs JSON',json.dumps(scenario,indent=2).encode(),'clean_cooking_inputs.json',mime='application/json',use_container_width=True,help='Export general settings and all five technologies’ input assumptions for documentation; no JSON import is implemented.')
    with st.expander('Model limitations and interpretation'):
        st.markdown('**Model limitations:** Imported costs and several company values are starting assumptions adapted from Excel; other costs and rates are illustrative. VAT is assumed fully creditable when applied; a 0% scenario removes both import and output VAT (not an exemption with irrecoverable input VAT). Tax relief is a signed same-activity comparison of border levies and gross output VAT. PAYE is a user-selected effective rate on the wage bill, not a statutory payroll calculation. CIT omits depreciation, tax losses and other statutory adjustments. Withholding tax is not added to PAYE or CIT. Confirm the actual tax law and reconcile the workbook before using these outputs as official fiscal estimates.')
