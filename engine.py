import math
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

def stress(name,rev,mat,op,rate,ar,inv,ap,loan):
    r=2400*(1+rev); vc=1448*(1+rev)+717.2*(1+rev)*mat; fc=742; ebit=r-vc-fc-480*op; interest=60+650*rate+loan*.095; tax=max(0,ebit-interest)*.25; ni=ebit-interest-tax; receiv=380*(1+rev)+r*.8*ar/365; inventory=460*(1+rev)*(1+inv); payable=250*(1+rev)*(1+ap); delta=receiv+inventory-payable-590; cfo=ni+80+interest-delta; signed=34+cfo-100-interest-60+loan; gap=max(0,-signed); cash=max(0,signed); cl=payable+120+gap; tl=cl+470+loan; equity=844+ni; assets=cash+receiv+inventory+890; ca=cash+receiv+inventory
    # funding deficit represented as unpaid obligations, not assumed funded debt; do not score unfunded state as actual balance sheet.
    z=.717*(ca-cl)/assets+.847*(equity-400)/assets+3.107*ebit/assets+.420*equity/tl+.998*r/assets
    return dict(scenario=name,revenue=r,ebit=ebit,net_income=ni,interest=interest,operating_cash_flow=cfo,closing_cash_before_funding=signed,funding_gap=gap,cash=cash,ar=receiv,inventory=inventory,ap=payable,working_capital=ca-cl,total_assets=assets,total_liabilities=tl,equity=equity,current_ratio=ca/cl,quick_ratio=(cash+receiv)/cl,dscr=cfo/(interest+60),z_private=z,zone=zone(z),balance_difference=assets-tl-equity)
