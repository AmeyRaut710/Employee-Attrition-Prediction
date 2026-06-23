import pandas as pd
import joblib
import shap
import numpy as np
import os

model = joblib.load("model.pkl")
encoders = joblib.load("encoders.pkl")
feature_names = joblib.load("feature_names.pkl")
accuracy = joblib.load("accuracy.pkl")
target_col = joblib.load("target_col.pkl")
cols_to_drop = joblib.load("cols_to_drop.pkl")
explainer = shap.TreeExplainer(model)

df = pd.read_csv("data/train.csv")

cat_cols = [c for c in df.columns if df[c].dtype == "object" and c != target_col and c not in cols_to_drop]
num_cols = [c for c in df.columns if df[c].dtype != "object" and c != target_col and c not in cols_to_drop]

all_processed = df.drop(columns=[col for col in cols_to_drop if col in df.columns], errors='ignore')
for col, le in encoders.items():
    if col in all_processed.columns:
        known_classes = set(le.classes_)
        all_processed[col] = all_processed[col].astype(str).apply(lambda x: x if x in known_classes else le.classes_[0])
        all_processed[col] = le.transform(all_processed[col].astype(str))
if target_col in all_processed.columns:
    all_processed = all_processed.drop(target_col, axis=1)

all_processed = all_processed.fillna(0)
for f in feature_names:
    if f not in all_processed.columns: all_processed[f] = 0
probs = model.predict_proba(all_processed[feature_names])
all_probs = probs[:, 1] if probs.shape[1] > 1 else np.zeros(probs.shape[0])

high = int((all_probs > 0.7).sum())
medium = int(((all_probs > 0.4) & (all_probs <= 0.7)).sum())
low = int((all_probs <= 0.4).sum())

predicted_attrition = int((all_probs > 0.5).sum())
retention_count = len(all_probs) - predicted_attrition

if len(all_processed) > 100:
    shap_sample = all_processed.sample(n=100, random_state=42)
else:
    shap_sample = all_processed
    
shap_vals = explainer.shap_values(shap_sample[feature_names], check_additivity=False)
if isinstance(shap_vals, list): shap_vals = shap_vals[1] if len(shap_vals) > 1 else shap_vals[0]
elif len(shap_vals.shape) == 3: shap_vals = shap_vals[:, :, 1] if shap_vals.shape[2] > 1 else shap_vals[:, :, 0]

mean_abs_shap = np.abs(shap_vals).mean(axis=0)
top_driver_indices = np.argsort(mean_abs_shap)[::-1][:6]

top_drivers_org = []
for idx in top_driver_indices:
    feat = feature_names[idx]
    top_drivers_org.append({
        "feature": feat,
        "label": ''.join([' '+c if c.isupper() else c for c in feat]).strip(),
        "importance": float(mean_abs_shap[idx])
    })
    
attrition_distribution = df.get(target_col, pd.Series(["Unknown"] * len(df))).value_counts().to_dict()

cat_charts = {}
for c in cat_cols[:3]:
    cat_charts[c] = {str(k): int(v) for k, v in df[c].value_counts().to_dict().items()}
    
num_charts = {}
for n in num_cols[:3]:
    if target_col in df.columns:
        avg_by_target = df.groupby(target_col)[n].mean().to_dict()
        num_charts[n] = {str(k): float(v) if pd.notna(v) else 0.0 for k, v in avg_by_target.items()}

dept_summaries = {}
dept_field = cat_cols[0] if cat_cols else None
if dept_field:
    dept_col_vals = df[dept_field].values
    unique_depts = df[dept_field].dropna().unique()
    for d in unique_depts:
        mask = (dept_col_vals == d)
        if mask.sum() == 0: continue
        dept_probs = all_probs[mask]
        dept_summaries[str(d)] = {
            "employees_at_risk": int((dept_probs > 0.5).sum()),
            "avg_risk": float(dept_probs.mean() * 100) if pd.notna(dept_probs.mean()) else 0.0,
            "main_reasons": ["Risk Factors..."],
            "recommendation": "Review policies."
        }
        
org_explanations = [f"{d['label']} is a key factor." for d in top_drivers_org[:5]]
exec_summary = f"Predicted high risk for {predicted_attrition} employees based on generic analysis."

insights = ["AI Insights generated successfully.", "Focus on top drivers to reduce risk."]

print("SUCCESS!")
