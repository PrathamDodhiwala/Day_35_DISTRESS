from main import *
import json
f=read('financial_features').merge(read('outcome_labels'),on=['company_id','year'],validate='one_to_one'); group=f.company_id.str[3:].astype(int)%10; y=f.financial_distress_outcome; X=f.select_dtypes('number').drop(columns=['year','financial_distress_outcome']); X=X.replace([np.inf,-np.inf],np.nan); tr=(group<6)&(f.year<=2021); va=group.between(6,7)&(f.year==2022); ca=group.between(6,7)&(f.year==2023); te=(group>=8)&(f.year==2024)
models={'Logistic regression':LogisticRegression(max_iter=2000,class_weight='balanced',random_state=35),'Random forest':RandomForestClassifier(n_estimators=100,min_samples_leaf=5,class_weight='balanced',random_state=35,n_jobs=2),'Gradient boosting':GradientBoostingClassifier(random_state=35)}
try:
 from xgboost import XGBClassifier
 models['XGBoost']=XGBClassifier(n_estimators=80,max_depth=3,n_jobs=2,random_state=35,scale_pos_weight=float((1-y[tr]).sum()/y[tr].sum()))
except ImportError:pass
out=[]
for name,m in models.items():
 steps=[SimpleImputer(add_indicator=True,keep_empty_features=True)];
 if name=='Logistic regression':steps.append(StandardScaler())
 p=make_pipeline(*steps,m); p.fit(X[tr],y[tr]); v=p.predict_proba(X[va])[:,1]; c=p.predict_proba(X[ca])[:,1]; calibrator=LogisticRegression().fit(c.reshape(-1,1),y[ca]); prob=calibrator.predict_proba(p.predict_proba(X[te])[:,1].reshape(-1,1))[:,1]; pred=prob>=.5; pr,re,_=precision_recall_curve(y[te],prob); obs,est=calibration_curve(y[te],prob,n_bins=5); out.append(dict(name=name,validation_ap=average_precision_score(y[va],v),auc=roc_auc_score(y[te],prob),ap=average_precision_score(y[te],prob),brier=brier_score_loss(y[te],prob),precision=precision_score(y[te],pred,zero_division=0),recall=recall_score(y[te],pred,zero_division=0),f1=f1_score(y[te],pred),matrix=confusion_matrix(y[te],pred).tolist(),pr=list(zip(re.tolist(),pr.tolist())),calibration=list(zip(est.tolist(),obs.tolist()))))
(P/'metrics.json').write_text(json.dumps(dict(models=out,split=[int(z.sum()) for z in [tr,va,ca,te]],positives=int(y[te].sum()),total=len(f),events=int(y.sum())))); print([(a['name'],a['auc'],a['ap']) for a in out]);print(len(checks),sum(c['passed'] for c in checks))
