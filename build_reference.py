import csv, math, random, pathlib, collections
P=pathlib.Path(__file__).parent

def save(name, rows):
    with (P/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def read(p):
    with open(p) as f:return list(csv.DictReader(f))
def div(a,b):return a/b if b>0 else None
def zone(z,lo=1.23,hi=2.9):return 'N/M' if z is None else 'Distress' if z<lo else 'Lower-risk' if z>hi else 'Grey'
def features(r,p=None):
    a=r['total_assets']; l=r['total_liabilities']; ca=r['current_assets']; cl=r['current_liabilities']; d=r['short_term_debt']+r['long_term_debt']; e=r['shareholders_equity']; s=r['revenue']; c=r['cogs']; ni=r['net_income']; cf=r['operating_cash_flow']; cash=r['cash']; i=r['interest_expense']; wc=ca-cl
    avg=lambda k:(r[k]+p[k])/2 if p else 0
    purchases=c+r['inventory']-p['inventory'] if p else 0
    dso=div(avg('accounts_receivable')*365,s) if p else None; dio=div(avg('inventory')*365,c) if p else None; dpo=div(avg('accounts_payable')*365,purchases) if p else None
    return dict(current_ratio=div(ca,cl),quick_ratio=div(cash+r['accounts_receivable'],cl),cash_ratio=div(cash,cl),working_capital=wc,wc_assets=div(wc,a),cfo_ratio=div(cf,cl),debt_equity=div(d,e),debt_assets=div(d,a),liabilities_assets=div(l,a),equity_ratio=div(e,a),interest_coverage=div(r['ebit'],i),dscr=div(cf,i+r['debt_repayments']),net_debt_ebitda=div(d-cash,r['ebitda']),roa=div(ni,avg('total_assets')) if p else None,roe=div(ni,avg('shareholders_equity')) if p and e>0 and p['shareholders_equity']>0 else None,gross_margin=div(s-c,s),ebitda_margin=div(r['ebitda'],s),operating_margin=div(r['ebit'],s),net_margin=div(ni,s),asset_turnover=div(s,avg('total_assets')) if p else None,inventory_turnover=div(c,avg('inventory')) if p else None,receivables_turnover=div(s,avg('accounts_receivable')) if p else None,dso=dso,dio=dio,dpo=dpo,ccc=dso+dio-dpo if None not in (dso,dio,dpo) else None,cfo_debt=div(cf,d),fcf=cf-r['capex'],monthly_burn=max(0,-cf)/12,cash_runway=div(max(0,cash),max(0,-cf)/12),revenue_growth=div(s-p['revenue'],p['revenue']) if p else None,ebitda_growth=div(r['ebitda']-p['ebitda'],p['ebitda']) if p else None,cfo_change=cf-p['operating_cash_flow'] if p else None)
def scores(r):
    a=r['total_assets']; l=r['total_liabilities']; cl=r['current_liabilities']; ca=r['current_assets']; e=r['shareholders_equity']; ni=r['net_income']; s=r['revenue']; eb=r['ebit']; w=ca-cl
    x=[div(w,a),div(r['retained_earnings'],a),div(eb,a),div(e,l),div(s,a)]
    zp=sum(i*j for i,j in zip(x,[.717,.847,3.107,.420,.998])) if None not in x else None
    zz=sum(i*j for i,j in zip(x[:4],[6.56,3.26,6.72,1.05])) if None not in x[:4] else None
    z=-4.336-4.513*ni/a+5.679*l/a+.004*ca/cl if a>0 and cl>0 else None
    sp=1.03*w/a+3.07*eb/a+.66*(eb-r['interest_expense'])/cl+.4*s/a if a>0 and cl>0 else None
    return dict(z_private=zp,z_private_zone=zone(zp),z_nonmanufacturing_demo=zz,z_public=None,ohlson=None,zmijewski=z,springate=sp)
H=[]
for q in read(P/'source_valuora_historical.csv'):
    v={k:float(x) for k,x in q.items() if k!='period'}; y=int(q['period'][2:]); ca=v['cash']+v['ar']+v['inventory']; cl=v['ap']+v['short_debt'];
    H.append(dict(company_id='CASE',year=y,industry='Manufacturing',company_size='Case',revenue=v['revenue'],cogs=v['cogs'],total_assets=ca+v['ppe'],current_assets=ca,noncurrent_assets=v['ppe'],cash=v['cash'],accounts_receivable=v['ar'],inventory=v['inventory'],accounts_payable=v['ap'],current_liabilities=cl,total_liabilities=cl+v['long_debt'],short_term_debt=v['short_debt'],long_term_debt=v['long_debt'],shareholders_equity=v['equity'],retained_earnings=v['equity']-400,ebit=v['ebit'],ebitda=v['ebitda'],net_income=v['net_income'],interest_expense=v['interest'],operating_cash_flow=v['cfo'],capex=v['capex'],debt_repayments=0.,cash_opex=v['opex'],depreciation=v['depreciation'],tax=v['tax']))
opening=dict(total_assets=1100.,shareholders_equity=570.,inventory=220.,accounts_receivable=180.,accounts_payable=150.,revenue=0.,ebitda=0.,operating_cash_flow=0.)
save('historical_financials.csv',H)
HS=[dict(year=r['year'],**scores(r),**features(r,H[i-1] if i else opening)) for i,r in enumerate(H)]; HS[0]['cfo_change']=None
save('expected_distress_scores.csv',HS)
# Synthetic panel: correlated latent vulnerability, future independent shock; not a score-derived label.
rng=random.Random(35026); D=[]; F=[]; L=[]
for j in range(500):
    latent=rng.gauss(0,1); scale=math.exp(rng.uniform(5.5,9)); industry=['Manufacturing','Retail','Services','Logistics'][j%4]; prev=None
    for y in range(2020,2025):
        latent=.75*latent+rng.gauss(0,.65); a=scale*(1.04**(y-2020))*rng.uniform(.85,1.15); s=a*rng.uniform(.7,1.8); l=a*min(1.25,max(.15,.50+.18*latent+rng.gauss(0,.07))); ca=a*rng.uniform(.28,.55); cash=ca*min(.55,max(.015,.23-.09*latent+rng.gauss(0,.05))); ar=(ca-cash)*.53; inv=ca-cash-ar; cl=l*rng.uniform(.38,.72); sd=cl*.45; ld=(l-cl)*.85; ap=cl-sd; e=a-l; eb=s*(.10-.055*latent+rng.gauss(0,.035)); dep=a*.035; interest=(sd+ld)*.09; ni=eb-interest-max(0,eb-interest)*.25; c=s*.68; cf=ni+dep+interest-a*(.025+.055*latent+rng.gauss(0,.025)); cap=a*.045; rep=sd*.2
        r=dict(company_id=f'SIM{j+1:04}',year=y,industry=industry,company_size='Small' if scale<1500 else 'Medium' if scale<5000 else 'Large',revenue=s,cogs=c,total_assets=a,current_assets=ca,noncurrent_assets=a-ca,cash=cash,accounts_receivable=ar,inventory=inv,accounts_payable=ap,current_liabilities=cl,total_liabilities=l,short_term_debt=sd,long_term_debt=ld,shareholders_equity=e,retained_earnings=e-a*.2,ebit=eb,ebitda=eb+dep,net_income=ni,interest_expense=interest,operating_cash_flow=cf,capex=cap,debt_repayments=rep,cash_opex=s-c-eb-dep,depreciation=dep,tax=max(0,eb-interest)*.25)
        # Simulated next-year payment shortfall event: operating receipts shock and refinancing uncertainty, not a legal bankruptcy event.
        future_cash=cash+cf+ a*rng.gauss(-.025-.035*latent,.09)-cap-rep-interest+ a*max(0,rng.gauss(.055-.025*latent,.045)); outcome=int(future_cash<0)
        D.append(r); F.append(dict(company_id=r['company_id'],year=y,industry=industry,company_size=r['company_size'],**features(r,prev))); L.append(dict(company_id=r['company_id'],year=y,prediction_date=f'{y}-06-30',outcome_observation_date=f'{y+1}-06-30',financial_distress_outcome=outcome));prev=r
save('company_financial_dataset.csv',D);save('financial_features.csv',F);save('outcome_labels.csv',L)
# One-year stress, FY26 run-rate starting position; signed cash analytical ledger, separate funding gap.
S=[]; R=[]
for name,rev,mat,op,rate,ar,inv,ap,loan in [('Base',0,0,0,0,0,0,0,0),('Revenue -10%',-.1,0,0,0,0,0,0,0),('Revenue -20%',-.2,0,0,0,0,0,0,0),('Materials +10%',0,.1,0,0,0,0,0,0),('Opex +10%',0,0,.1,0,0,0,0,0),('Interest +2pp',0,0,0,.02,0,0,0,0),('Collections +15 days',0,0,0,0,15,0,0,0),('Inventory +20%',0,0,0,0,0,.2,0,0),('Supplier credit -20%',0,0,0,0,0,0,-.2,0),('Borrowing +100',0,0,0,0,0,0,0,100),('Severe',-.2,.15,.1,.03,20,.25,-.2,0)]:
    S.append(dict(scenario=name,revenue_change=rev,material_rate_change=mat,opex_rate_change=op,interest_rate_increment=rate,extra_collection_days=ar,inventory_change=inv,payables_change=ap,new_borrowing=loan))
    r=2400*(1+rev); vc=1448*(1+rev)+717.2*(1+rev)*mat; fc=742; ebit=r-vc-fc-480*op; interest=60+650*rate+loan*.095; tax=max(0,ebit-interest)*.25; ni=ebit-interest-tax; receiv=380*(1+rev)+r*.8*ar/365; inventory=460*(1+rev)*(1+inv); payable=250*(1+rev)*(1+ap); delta=receiv+inventory-payable-590; cfo=ni+80+interest-delta; signed=34+cfo-100-interest-60+loan; gap=max(0,-signed); cash=max(0,signed); cl=payable+120+gap; tl=cl+470+loan; equity=844+ni; assets=cash+receiv+inventory+890; ca=cash+receiv+inventory
    # funding deficit represented as unpaid obligations, not assumed funded debt; do not score unfunded state as actual balance sheet.
    z=.717*(ca-cl)/assets+.847*(equity-400)/assets+3.107*ebit/assets+.420*equity/tl+.998*r/assets
    R.append(dict(scenario=name,revenue=r,ebit=ebit,net_income=ni,interest=interest,operating_cash_flow=cfo,closing_cash_before_funding=signed,funding_gap=gap,cash=cash,ar=receiv,inventory=inventory,ap=payable,working_capital=ca-cl,total_assets=assets,total_liabilities=tl,equity=equity,current_ratio=ca/cl,quick_ratio=(cash+receiv)/cl,dscr=cfo/(interest+60),z_private=z,zone=zone(z),balance_difference=assets-tl-equity))
save('stress_scenario_assumptions.csv',S);save('expected_stress_results.csv',R)
assert max(abs(r['balance_difference']) for r in R)<1e-8
assert max(abs(r['total_assets']-r['total_liabilities']-r['shareholders_equity']) for r in D+H)<1e-8
print('history',HS);print('stress',[(r['scenario'],round(r['closing_cash_before_funding'],2),round(r['z_private'],3)) for r in R]);print('labels',collections.Counter(x['financial_distress_outcome'] for x in L))
# model input definitions and examples
params=[dict(model=m,formula=f,lower_cutoff=lo,upper_cutoff=hi,applicability=a) for m,f,lo,hi,a in [('Altman Z','1.2*WC/TA+1.4*RE/TA+3.3*EBIT/TA+0.6*MVE/TL+Sales/TA',1.81,2.99,'Listed manufacturing; observed market equity'),('Altman Z prime','0.717*WC/TA+0.847*RE/TA+3.107*EBIT/TA+0.420*BVE/TL+0.998*Sales/TA',1.23,2.9,'Private manufacturing'),('Altman Z double prime','6.56*WC/TA+3.26*RE/TA+6.72*EBIT/TA+1.05*BVE/TL',1.1,2.6,'Nonmanufacturing nonfinancial; no constant'),('Ohlson model 1','-1.32-0.407*ln(TA/GNP)+6.03*TL/TA-1.43*WC/TA+0.0757*CL/CA-1.72*OENEG-2.37*NI/TA-1.83*FFO/TL+0.285*INTWO-0.521*CHIN',.038,'','Historical logistic transform cutoff; requires original size convention'),('Zmijewski','-4.336-4.513*NI/TA+5.679*TL/TA+0.004*CA/CL',0,'','Probit index; >=0 flags elevated risk'),('Springate','1.03*WC/TA+3.07*EBIT/TA+0.66*PBT/CL+0.4*Sales/TA',.862,'','Historical screen; <0.862 elevated risk')]]
save('distress_model_parameters.csv',params)
# Worked example common ratios: WC/TA .2, RE/TA .1, EBIT/TA .1, equity/liab 1, sales/TA 1.5; Ohlson example assets normalized to 100, GNP=1, CA=40 CL=20 NI=5 priorNI=4 FFO=10 TL=50
O=-1.32-.407*math.log(100)+6.03*.5-1.43*.2+.0757*.5-2.37*.05-1.83*.2-.521/9
EX=[('Public Z',1.2*.2+1.4*.1+3.3*.1+.6*1+1.5),('Private Z',.717*.2+.847*.1+3.107*.1+.420*1+.998*1.5),('Nonmanufacturing Z',6.56*.2+3.26*.1+6.72*.1+1.05),('Ohlson index',O),('Ohlson logistic transform',1/(1+math.exp(-O)))]
T=[]
def test(name,inp,formula,expected,tol=1e-6):T.append(dict(test_id=f'D{len(T)+1:02}',test=name,inputs=inp,formula=formula,expected=expected,tolerance=tol,actual_application='',status='Pending'))
for name,val in EX:test(name,'Illustrative example in methodology',name,val)
for i,r in enumerate(HS):
 for k in ['z_private','current_ratio','quick_ratio','cash_ratio','interest_coverage','zmijewski','springate','fcf','ccc']:
  test(k,f"FY{r['year']}",k+' per methodology',r[k])
for r in R:test('Stress cash',r['scenario'],'34+CFO-100-interest-60+new borrowing',r['closing_cash_before_funding'])
for name,inp,f,v in [('Zero assets','TA=0','ratio guard','N/M'),('Zero interest','interest=0','coverage guard','N/M'),('Negative equity','equity=-10','D/E guard','N/M'),('Negative retained earnings','RE=-10, TA=100','RE/TA',-.1),('Negative EBIT','EBIT=-10, interest=5','EBIT/interest',-2),('Negative WC','CA=10 CL=20','CA-CL',-10),('Missing input','cash blank','schema validation','Reject'),('Wrong applicability','private company, public Z','market equity required','N/M'),('Private lower boundary','Z=1.23','inclusive grey','Grey'),('Private upper boundary','Z=2.9','inclusive grey','Grey'),('Debt service','CFO=100, interest=20, principal=30','100/(20+30)',2),('Historical reconciliation','FY2026','1744-900-844',0),('Severe funding gap','Severe','max(0,-cash)',R[-1]['funding_gap']),('CFO deterioration','FY2026 vs FY2025','72.5-124.5',-52)]:test(name,inp,f,v)
save('validation_cases.csv',T)
