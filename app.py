from flask import Flask, render_template, jsonify, request
import pandas as pd
import joblib
import shap
import numpy as np
import os
from model import process_and_train, train_and_save_model

app = Flask(__name__)

df = None
model = None
encoders = None
feature_names = None
accuracy = "N/A"
explainer = None
target_col = None
cols_to_drop = []

def load_globals():
    global model, encoders, feature_names, accuracy, explainer, target_col, cols_to_drop
    if os.path.exists("model.pkl"):
        try:
            model = joblib.load("model.pkl")
            encoders = joblib.load("encoders.pkl")
            feature_names = joblib.load("feature_names.pkl")
            accuracy = joblib.load("accuracy.pkl")
            target_col = joblib.load("target_col.pkl")
            cols_to_drop = joblib.load("cols_to_drop.pkl")
            explainer = shap.TreeExplainer(model)
        except Exception as e:
            print("Error loading globals:", e)

if not os.path.exists("model.pkl"):
    print("model.pkl not found, training the model...")
    train_and_save_model()

load_globals()

def translate_feature(feature_name, is_risk):
    formatted_name = ''.join([' '+c if c.isupper() else c for c in feature_name]).strip()
    return f"{'Problematic' if is_risk else 'Favorable'} {formatted_name.lower()}"

def get_recommendation(feature_name):
    return "Consider a stay interview to discuss concerns."

def preprocess_instance(raw_row):
    row_df = pd.DataFrame([raw_row])
    row_df = row_df.drop(columns=[col for col in cols_to_drop if col in row_df.columns], errors='ignore')
    
    for col, le in encoders.items():
        if col in row_df.columns:
            known_classes = set(le.classes_)
            row_df[col] = row_df[col].astype(str).apply(lambda x: x if x in known_classes else le.classes_[0])
            row_df[col] = le.transform(row_df[col].astype(str))
            
    if target_col in row_df.columns:
        row_df = row_df.drop(target_col, axis=1)
        
    row_df = row_df.fillna(0)
    for f in feature_names:
        if f not in row_df.columns:
            row_df[f] = 0
    return row_df[feature_names]

@app.route('/upload', methods=['POST'])
def upload():
    global df
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    
    if file:
        filename = file.filename
        try:
            if filename.endswith('.csv'):
                uploaded_df = pd.read_csv(file)
            elif filename.endswith(('.xls', '.xlsx')):
                uploaded_df = pd.read_excel(file)
            else:
                return jsonify({"error": "Unsupported format"}), 400
                
            uploaded_df = uploaded_df.ffill().bfill()
            df = uploaded_df
            return jsonify({"success": "Dataset uploaded and processed successfully"})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/employees')
def employees():
    if df is None: return jsonify({"error": "No dataset uploaded"}), 400
        
    employee_list = []
    
    cat_cols = [c for c in df.columns if df[c].dtype == "object" and c != target_col and c not in cols_to_drop]
    dept_field = cat_cols[0] if cat_cols else None
    
    id_cols = [c for c in cols_to_drop if "id" in c.lower() or "number" in c.lower() or "employee" in c.lower()]
    id_field = id_cols[0] if id_cols and id_cols[0] in df.columns else None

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
    all_probs = model.predict_proba(all_processed[feature_names])[:, 1]
    
    for i in range(len(df)):
        row = df.iloc[i]
        emp_id = int(row[id_field]) if id_field and pd.notna(row.get(id_field)) else i
        
        group_val = str(row[dept_field]) if dept_field in df.columns else "?"
        letter = group_val[0] if len(group_val) > 0 else "?"
        
        prob = all_probs[i]
        risk_level = "Low"
        if prob > 0.7: risk_level = "High"
        elif prob > 0.4: risk_level = "Medium"
            
        attrition_status = str(row.get(target_col, "Unknown"))
        
        emp = {
            "id": emp_id,
            "name": f"Employee {emp_id}",
            "letter": letter,
            "department": group_val,
            "risk_level": risk_level,
            "attrition": attrition_status
        }
        employee_list.append(emp)
    return jsonify(employee_list)

@app.route('/employee/<int:id>')
def employee(id):
    if df is None: return jsonify({"error": "No dataset uploaded"}), 400
        
    id_cols = [c for c in cols_to_drop if "id" in c.lower() or "number" in c.lower() or "employee" in c.lower()]
    id_field = id_cols[0] if id_cols and id_cols[0] in df.columns else None
    
    if id_field:
        emp_data = df[df[id_field] == id]
    else:
        if id < len(df): emp_data = df.iloc[[id]]
        else: emp_data = pd.DataFrame()
        
    if emp_data.empty: return jsonify({"error": "Employee not found"}), 404
        
    row = emp_data.iloc[0]
    
    attrs = {k: str(v) for k, v in row.to_dict().items() if k not in cols_to_drop and k != target_col}
    top_attrs = {}
    for f in list(attrs.keys())[:5]:
        top_attrs[f] = attrs[f]
        
    employee_details = {
        "id": id,
        "name": f"Employee {id}",
        "attributes": top_attrs
    }
    return jsonify(employee_details)

@app.route('/predict', methods=['POST'])
def predict():
    if df is None: return jsonify({"error": "No dataset uploaded"}), 400
        
    data = request.json
    emp_id = data.get('id')
    
    id_cols = [c for c in cols_to_drop if "id" in c.lower() or "number" in c.lower() or "employee" in c.lower()]
    id_field = id_cols[0] if id_cols and id_cols[0] in df.columns else None
    
    if id_field:
        emp_data = df[df[id_field] == emp_id]
    else:
        if emp_id < len(df): emp_data = df.iloc[[emp_id]]
        else: emp_data = pd.DataFrame()
        
    if emp_data.empty: return jsonify({"error": "Employee not found"}), 404
        
    raw_row = emp_data.iloc[0]
    X_instance = preprocess_instance(raw_row)
    probs = model.predict_proba(X_instance)
    prob = probs[0][1] if probs.shape[1] > 1 else 0.0
    
    risk_level = "Low"
    if prob > 0.7: risk_level = "High"
    elif prob > 0.4: risk_level = "Medium"
        
    shap_vals = explainer.shap_values(X_instance, check_additivity=False)
    if isinstance(shap_vals, list): shap_values_class1 = shap_vals[1][0] if len(shap_vals) > 1 else shap_vals[0][0]
    elif len(shap_vals.shape) == 3: shap_values_class1 = shap_vals[0, :, 1] if shap_vals.shape[2] > 1 else shap_vals[0, :, 0]
    else: shap_values_class1 = shap_vals[0]
        
    expected_value = explainer.expected_value
    if isinstance(expected_value, list) or isinstance(expected_value, np.ndarray):
        base_val = expected_value[1] if len(expected_value) > 1 else expected_value[0]
    else:
        base_val = expected_value
        
    feature_contributions = []
    for i, col in enumerate(feature_names):
        val = shap_values_class1[i]
        feature_contributions.append({"feature": col, "value": float(val), "actual_value": str(raw_row.get(col, ""))})
        
    feature_contributions.sort(key=lambda x: abs(x["value"]), reverse=True)
    
    raw_strengths = [f for f in feature_contributions if f["value"] < -0.01][:4]
    raw_weaknesses = [f for f in feature_contributions if f["value"] > 0.01][:4]
    
    strengths = [{"feature": translate_feature(f["feature"], False), "actual_value": f["actual_value"]} for f in raw_strengths]
    weaknesses = [{"feature": translate_feature(f["feature"], True), "actual_value": f["actual_value"]} for f in raw_weaknesses]
    why_leave = [translate_feature(f["feature"], True) for f in raw_weaknesses]
    
    recommendation = "No immediate action required."
    if raw_weaknesses:
        recommendation = get_recommendation(raw_weaknesses[0]["feature"])
        
    return jsonify({
        "probability": float(prob),
        "risk_level": risk_level,
        "base_value": float(base_val),
        "strengths": strengths,
        "weaknesses": weaknesses,
        "why_leave": why_leave,
        "recommendation": recommendation,
        "top_factors": feature_contributions[:5]
    })
    
@app.route('/analytics')
def analytics():
    if df is None: return jsonify({"error": "No dataset uploaded"}), 400
        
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
    
    mean_abs_shap = model.feature_importances_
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

    return jsonify({
        "attrition_distribution": {str(k): int(v) for k, v in attrition_distribution.items()},
        "risk_categories": {"High": high, "Medium": medium, "Low": low},
        "predicted_attrition": predicted_attrition,
        "retention_count": retention_count,
        "ai_insights": insights,
        "training_accuracy": float(accuracy) if accuracy != "N/A" else "N/A",
        "dept_summaries": dept_summaries,
        "org_explanations": org_explanations,
        "exec_summary": exec_summary,
        "top_drivers": top_drivers_org,
        "cat_charts": cat_charts,
        "num_charts": num_charts
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)