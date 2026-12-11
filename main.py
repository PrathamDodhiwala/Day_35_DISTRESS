from pathlib import Path
import pandas as pd, numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from engine import features,scores,stress
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import roc_auc_score,average_precision_score,brier_score_loss,precision_score,recall_score,f1_score,confusion_matrix,precision_recall_curve
from sklearn.calibration import calibration_curve
P=Path(__file__).resolve().parent; D=P.parent/'financial_reference'; app=FastAPI()
def read(n): return pd.read_csv(D/(n+'.csv'))
def records(d): return d.astype(object).where(pd.notna(d),None).to_dict('records')
h=records(read('historical_financials')); opening=dict(total_assets=1100.,shareholders_equity=570.,inventory=220.,accounts_receivable=180.,accounts_payable=150.,revenue=0.,ebitda=0.,operating_cash_flow=0.)
history=[dict(year=r['year'],**scores(r),**features(r,h[i-1] if i else opening)) for i,r in enumerate(h)]; history[0]['cfo_change']=None
ass=records(read('stress_scenario_assumptions')); scenarios=[stress(*r.values()) for r in ass]
checks=[]
for actual,ref in [(history,records(read('expected_distress_scores'))),(scenarios,records(read('expected_stress_results')))]:
 for a,b in zip(actual,ref):
  for k,v in b.items():
   x=a[k]; ok=abs(x-v)<1e-6 if isinstance(v,(float,int)) and isinstance(x,(float,int)) else x==v
   checks.append(dict(record=str(next(iter(a.values()))),field=k,passed=bool(ok)))
@app.get('/')
def home():return FileResponse(P/'index.html')
@app.get('/api')
def data():return dict(history=history,scenarios=scenarios,assumptions=ass,checks=checks,raw=h)
@app.post('/stress')
def custom(r:dict):
 try:
  vals=[float(r[k]) for k in list(ass[0])[1:]]
  if not all(np.isfinite(vals)) or min(vals[0],vals[1],vals[2],vals[5],vals[6])<=-1 or vals[7]<0:raise ValueError()
  return stress('Custom',*vals)
 except Exception:raise HTTPException(422,'Invalid assumptions')
@app.get('/export')
def export():return FileResponse(D/'expected_stress_results.csv',filename='reference_stress_results.csv')
@app.get('/metrics')
def metrics():return __import__('json').loads((P/'metrics.json').read_text())
