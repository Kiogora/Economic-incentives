"""Simple clean cooking fiscal incentives demonstration, Streamlit web app."""
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from model import TECHS,TAX_NAMES,COMPANY_NAMES,INDUSTRY_NAMES,Settings,defaults,simulate,calculate_company,DUTY_OPTIONS,import_breakdown

st.set_page_config(page_title='Clean Cooking Tax Incentives',page_icon='🔥',layout='wide',initial_sidebar_state='expanded')
st.markdown('''<style>.block-container{padding-top:1rem;max-width:1550px}
[data-testid="stSidebar"]{background:#f8fafc}
[data-testid="stMetric"]{border:1px solid #e1e5ec;border-radius:12px;padding:14px}
[data-testid="stSlider"]{padding:0}
</style>''',unsafe_allow_html=True)
if 'tables' not in st.session_state:st.session_state.tables=defaults()
if 'reset_no' not in st.session_state:st.session_state.reset_no=0
st.title('Clean Cooking Tax Incentives Simulator')
st.caption('Uganda · EED Advisory · Change driving inputs to see how stove sales, employment, PAYE and CIT affect government revenue')

with st.sidebar:
    st.header('Main assumptions')
    fx=st.number_input('Exchange rate (UGX per USD)',value=3505.0,min_value=1.0,step=25.0,key=f'fx-{st.session_state.reset_no}')
    wage=st.number_input('Annual wages per worker (UGX)',value=3120000.0,min_value=0.0,step=120000.0,key=f'wage-{st.session_state.reset_no}')
    cit=st.slider('CIT (%)',0,50,30,key=f'cit-{st.session_state.reset_no}')
    paye=st.slider('Effective PAYE (% of total wages)',0.0,25.0,25.0,0.5,
                   key=f'paye-{st.session_state.reset_no}',
                   help='Scenario rate: 25% effective PAYE on formal wages, weighted by the formal share of the wage bill.')
    st.caption('0% informal · 12.5% semi-formal · 25% fully formal')
    st.caption(f'Implied formal wage share: {paye/25:.0%} (assuming a 25% rate on formal wages).')
    year=st.number_input('First year',min_value=2020,max_value=2100,value=2027,key=f'year-{st.session_state.reset_no}')
    st.divider()
    phone=st.toggle('Phone view: edit one technology',value=False)
    technology=st.selectbox('Technology',TECHS) if phone else None
    if st.button('Reset inputs',use_container_width=True):
        st.session_state.tables=defaults();st.session_state.reset_no+=1;st.rerun()

settings=Settings(fx=fx,wage_ugx=wage,paye_pct=paye,cit_pct=cit,start_year=int(year))

# Sliders are embedded in the same grid as the row names and technology columns.
def input_table(key,rows):
    tab=st.session_state.tables[key]
    initial=defaults()[key]
    techs=[technology] if phone else list(TECHS)
    widths=[2.35]+[1]*len(techs)
    header=st.columns(widths)
    header[0].markdown('**Input**')
    for c,t in zip(header[1:],techs):c.markdown(f'**{t}**')
    for ix,row in enumerate(rows):
        cols=st.columns(widths,vertical_alignment='center',gap='small')
        isusd='(USD/' in row
        label=row.replace('USD/stove','UGX/stove').replace('USD/firm','UGX/firm')
        cols[0].markdown(label)
        for c,t in zip(cols[1:],techs):
            raw=float(tab.at[row,t]); val=raw*fx if isusd else raw
            percent='(%)' in row
            reference=float(initial.at[row,t])*(fx if isusd else 1)
            upper=94.0 if row=='Profit margin (%)' else 100.0 if percent else 40.0 if row in INDUSTRY_NAMES[2:] else max(10.,reference*3.,1000. if 'sales' in row.lower() or 'cost' in row.lower() else 100.)
            step=.5 if percent else max(100.,round(max(reference,1000)/200/100)*100) if isusd else 1.0
            new=c.slider(f'{row} – {t}',min_value=0.,max_value=float(upper),value=float(min(upper,val)),step=float(step),
                        label_visibility='collapsed',key=f'{st.session_state.reset_no}-{key}-{ix}-{t}-{fx if isusd else 0}',
                        help=f'{t}: {label}')
            c.caption(f'{new:,.0f}' if not percent else f'{new:,.1f}%')
            tab.at[row,t]=new/fx if isusd else new
    st.session_state.tables[key]=tab

with st.expander('How this model works',expanded=True):
    st.markdown('''The Excel workbook **260826_Economic_Incentives_Final model_V2.xlsm** separates the clean cooking market into **Early stage** and **Mid-stage**. Its calculation flow is **unit costs → company costs and annual stove sales → wages and profit → PAYE and CIT**. The workbook also has tax, assumptions, and industry sheets.

This simplified app keeps the same five clean cooking technologies as columns: **Ethanol, LPG, Electricity, Biogas and Biomass**. It applies the number of firms and years for each stage to the company figures. **No extra sales or workers are assumed because of incentives.**

For a transparent view of incentive costs, the charts show **CIT + PAYE minus illustrative tax relief**. This is a fiscal contribution indicator, **not a forecast of additional tax revenue compared with a no-incentive economy**. PAYE and CIT receipts are also shown separately.''')

st.info('**Demonstration recovery scenario:** Mid-stage defaults have higher annual stove sales and more workers, while the profit margin remains **40%**. Mid-stage VAT is set to **9%** (versus **0%** early and **18%** baseline) to illustrate partial withdrawal of incentives. These are demonstration assumptions, not measured impacts or prescribed tax rates. All remain editable.')

st.header('1. Number of firms and years')
st.caption('Each technology can have its own number of firms and duration of each stage.')
input_table('industry',INDUSTRY_NAMES)

def tax_table(key):
    tab=st.session_state.tables[key]
    techs=[technology] if phone else list(TECHS)
    # Fixed rates from the supplied chart; withholding is retained from v6.
    fixed={TAX_NAMES[2]:1.5,TAX_NAMES[4]:1.0,TAX_NAMES[3]:6.0}
    widths=[2.35]+[1]*len(techs)
    header=st.columns(widths)
    header[0].markdown('**Tax / levy**')
    for c,t in zip(header[1:],techs):c.markdown(f'**{t}**')
    for row in (TAX_NAMES[0],TAX_NAMES[2],TAX_NAMES[4],TAX_NAMES[1],TAX_NAMES[3]):
        cols=st.columns(widths,vertical_alignment='center',gap='small')
        cols[0].markdown(row if row not in fixed else f'{row.split(" (%)")[0]} ({fixed[row]:g}%)')
        for c,t in zip(cols[1:],techs):
            raw=float(tab.at[row,t])
            widget_key=f'{st.session_state.reset_no}-{key}-{row}-{t}'
            if row==TAX_NAMES[0]:
                new=c.selectbox(f'{row} – {t}',DUTY_OPTIONS,index=DUTY_OPTIONS.index(int(raw)),
                                format_func=lambda x:f'{x}%',label_visibility='collapsed',key=widget_key)
            elif row==TAX_NAMES[1]:
                # Slider includes zero (off), 9% demonstration, and 18% full VAT.
                new=c.slider(f'{row} – {t}',0.0,18.0,raw,0.5,format='%.1f%%',
                             label_visibility='collapsed',key=widget_key)
            else:
                enabled=c.checkbox(f'{row} – {t}',value=raw>0,key=widget_key,label_visibility='collapsed')
                new=fixed[row] if enabled else 0.0
            tab.at[row,t]=new
    st.session_state.tables[key]=tab

st.header('2. Tax rates and stove prices')
st.caption('Set duties, switch individual levies on or off, and adjust VAT (0% switches it off). Each technology and stage has its own tax profile. Rates are scenario inputs, not a statutory tariff classification.')
for tab,key in zip(st.tabs(['Baseline','Early stage','Mid-stage']),['tax_baseline','tax_early','tax_mid']):
    with tab:tax_table(key)
st.caption('Withholding tax (legacy 6% assumption) is shown separately as an advance tax/cash-flow item; it does not increase the modelled stove price or count as additional tax revenue.')

st.header('3. Company dynamics')
st.caption('DRIVING variables: editable sliders. DRIVEN variables: calculated automatically and read-only.')
for tab,key,tax_key in zip(st.tabs(['Early stage','Mid-stage']),['company_early','company_mid'],['tax_early','tax_mid']):
    with tab:
        st.markdown('**Driving variables — change these values**')
        input_table(key,COMPANY_NAMES)
        st.markdown('**Driven variables — calculated automatically (cannot be edited)**')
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
        techs_to_show = [technology] if phone else list(TECHS)
        out = {}
        for tech in techs_to_show:
            vals = calculate_company(st.session_state.tables[key][tech], st.session_state.tables[tax_key][tech],
                                     st.session_state.tables['tax_baseline'][tech], 1, settings)
            out[tech] = {label: vals[source] for label,source in output_rows.items()}
        st.dataframe(pd.DataFrame(out).style.format('{:,.0f}'), use_container_width=True)
        st.caption('Per firm, per year; results recalculate when the sliders above or the left-hand settings change. The retail price includes output VAT, with import VAT assumed fully recoverable. The baseline uses the same company assumptions and margin, changing only taxes.')

st.subheader('Stove price sensitivity to import duty')
st.caption('Compare all four duty bands while holding the selected stage’s other tax rates and company assumptions constant. Changes to the tax tables above also update the fiscal model below.')
left,right=st.columns(2)
profile=left.selectbox('Tax profile', ['Baseline','Early stage','Mid-stage'])
selected_tech=right.selectbox('Technology for price comparison',TECHS,index=TECHS.index(technology) if phone else 0)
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
    st.caption('Retail price includes business costs and target margin. Import VAT is credited against output VAT; it is not added twice. Baseline profile uses early-stage company inputs.')
    price_rows=['Selling price before VAT (UGX)','Selling price per stove (UGX)','Baseline selling price per stove (UGX)','Price change vs baseline (UGX/stove)']
    st.dataframe(pd.DataFrame(retail_cases,index=labels)[price_rows].T.style.format('{:,.0f}'),use_container_width=True)

try: annual,details=simulate(st.session_state.tables,settings)
except (ValueError,OverflowError) as e:st.error(str(e));st.stop()
if annual.empty:st.info('Set at least one stage to one year to see results.');st.stop()

st.header('4. Government revenue')
st.caption('Tax receipts from company income tax (CIT) and employee income tax (PAYE), plus a signed tax-relief measure (baseline minus scenario border levies and VAT, holding company activity constant).')
total_cit=annual['CIT (UGX)'].sum();total_paye=annual['PAYE (UGX)'].sum();relief=annual['Tax relief (UGX)'].sum()
a,b,c=st.columns(3)
a.metric('CIT collected',f'UGX {total_cit:,.0f}')
b.metric('PAYE collected',f'UGX {total_paye:,.0f}')
c.metric('Tax relief',f'UGX {relief:,.0f}')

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

st.subheader('Revenue by technology')
view=st.radio('Choose result',['CIT + PAYE','CIT','PAYE','Tax relief','Cumulative fiscal contribution'],horizontal=True)
columns={'CIT + PAYE':'CIT + PAYE (UGX)','CIT':'CIT (UGX)','PAYE':'PAYE (UGX)','Tax relief':'Tax relief (UGX)','Cumulative fiscal contribution':'Fiscal contribution after relief (UGX)'}
chart=details[['Year','Technology',columns[view]]].copy()
if view=='Cumulative fiscal contribution':chart[columns[view]]=chart.groupby('Technology')[columns[view]].cumsum()
fig2=px.line(chart,x='Year',y=columns[view],color='Technology',markers=True,category_orders={'Technology':list(TECHS)})
fig2.update_layout(height=410,margin=dict(l=10,r=10,t=20,b=10))
st.plotly_chart(fig2,use_container_width=True)
summary=details.groupby(['Technology','Stage'],as_index=False)[['CIT (UGX)','PAYE (UGX)','Tax relief (UGX)','Fiscal contribution after relief (UGX)']].sum()
st.dataframe(summary.style.format({c:'{:,.0f}' for c in summary.columns if c.endswith('(UGX)')}),hide_index=True,use_container_width=True)

st.subheader('Download data')
a,b,c=st.columns(3)
a.download_button('Annual totals CSV',annual.to_csv(index=False).encode('utf-8-sig'),'annual_tax_results_ugx.csv',mime='text/csv',use_container_width=True)
b.download_button('Technology results CSV',details.to_csv(index=False).encode('utf-8-sig'),'technology_tax_results_ugx.csv',mime='text/csv',use_container_width=True)
scenario={'settings':settings.__dict__,'tables':{key:tab.to_dict() for key,tab in st.session_state.tables.items()}}
c.download_button('Save inputs JSON',json.dumps(scenario,indent=2).encode(),'clean_cooking_inputs.json',mime='application/json',use_container_width=True)
st.info('**Model limitations:** Imported costs and several company values are starting assumptions adapted from Excel; other costs and rates are illustrative. VAT is assumed fully creditable when applied; a 0% scenario removes both import and output VAT (not an exemption with irrecoverable input VAT). Tax relief is a signed same-activity comparison of border levies and gross output VAT. PAYE is a user-selected effective rate on the wage bill, not a statutory payroll calculation. CIT omits depreciation, tax losses and other statutory adjustments. Withholding tax is not added to PAYE or CIT. Confirm the actual tax law and reconcile the workbook before using these outputs as official fiscal estimates.')
