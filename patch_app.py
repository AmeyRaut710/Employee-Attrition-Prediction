import re
import sys

try:
    with open('app.py', 'r') as f:
        content = f.read()
except FileNotFoundError:
    print("app.py not found.")
    sys.exit(1)

# 1. Add feature_descriptions and translate_feature
xai_code = """
feature_descriptions = {
    'OverTime': {'high': 'Works overtime frequently', 'low': 'Does not work overtime', 'rec': 'Discuss workload distribution and reduce overtime.'},
    'JobSatisfaction': {'high': 'Has low job satisfaction', 'low': 'High job satisfaction', 'rec': 'Conduct a 1-on-1 to understand dissatisfaction and improve engagement.'},
    'MonthlyIncome': {'high': 'Salary is below expectations', 'low': 'Competitive salary', 'rec': 'Review compensation package against market rates.'},
    'WorkLifeBalance': {'high': 'Reported poor work-life balance', 'low': 'Good work-life balance', 'rec': 'Discuss flexible working hours or workload reduction.'},
    'YearsSinceLastPromotion': {'high': 'Limited promotion opportunities recently', 'low': 'Recently promoted', 'rec': 'Discuss career roadmap and potential promotion timeline.'},
    'YearsAtCompany': {'high': 'Short tenure or feeling stagnant', 'low': 'Long tenure in company', 'rec': 'Ensure proper onboarding or discuss role rotation.'},
    'Age': {'high': 'Age factor (younger employees tend to leave faster)', 'low': 'Stable age demographic', 'rec': 'Offer mentorship or growth programs.'},
    'EnvironmentSatisfaction': {'high': 'Low environment satisfaction', 'low': 'Happy with work environment', 'rec': 'Check for team dynamic issues or workspace improvements.'},
    'PerformanceRating': {'high': 'Lower performance rating', 'low': 'Strong performance rating', 'rec': 'Provide additional training or clear performance goals.'},
    'RelationshipSatisfaction': {'high': 'Poor relationship with manager/team', 'low': 'Good relationship with manager', 'rec': 'Address potential friction with management or team.'},
    'JobInvolvement': {'high': 'Low job involvement', 'low': 'Highly involved in job', 'rec': 'Assign more meaningful or challenging tasks.'},
    'DistanceFromHome': {'high': 'Long commute distance', 'low': 'Short commute', 'rec': 'Consider offering remote work options.'}
}

def translate_feature(feature_name, is_risk):
    mapping = feature_descriptions.get(feature_name)
    if mapping:
        return mapping['high' if is_risk else 'low']
    formatted_name = ''.join([' '+c if c.isupper() else c for c in feature_name]).strip()
    return f"{'Problematic' if is_risk else 'Favorable'} {formatted_name.lower()}"

def get_recommendation(feature_name):
    return feature_descriptions.get(feature_name, {}).get('rec', 'Schedule a stay interview to discuss concerns.')

"""

content = content.replace("cols_to_drop = [\"EmployeeCount\", \"EmployeeNumber\", \"Over18\", \"StandardHours\"]", "cols_to_drop = [\"EmployeeCount\", \"EmployeeNumber\", \"Over18\", \"StandardHours\"]\n" + xai_code)

# 2. Update /predict
old_predict = """    strengths = [f for f in feature_contributions if f["value"] < -0.01][:4]
    weaknesses = [f for f in feature_contributions if f["value"] > 0.01][:4]
    
    return jsonify({
        "probability": float(prob),
        "risk_level": risk_level,
        "base_value": float(base_val),
        "strengths": strengths,
        "weaknesses": weaknesses,
        "top_factors": feature_contributions[:5]
    })"""

new_predict = """    raw_strengths = [f for f in feature_contributions if f["value"] < -0.01][:4]
    raw_weaknesses = [f for f in feature_contributions if f["value"] > 0.01][:4]
    
    strengths = [translate_feature(f["feature"], is_risk=False) for f in raw_strengths]
    weaknesses = [translate_feature(f["feature"], is_risk=True) for f in raw_weaknesses]
    why_leave = [translate_feature(f["feature"], is_risk=True) for f in raw_weaknesses]
    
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
    })"""
content = content.replace(old_predict, new_predict)

# 3. Update /analytics
old_analytics = """    # Generate Insights
    insights = []
    top_dept = max(dept_percentages, key=dept_percentages.get) if dept_percentages else "None"
    insights.append(f"{top_dept} department has highest predicted attrition risk based on current data.")
    insights.append(f"High risk employees currently make up {round(high/len(all_probs)*100, 1) if len(all_probs) > 0 else 0}% of the workforce.")
    insights.append("Job satisfaction is the strongest retention factor.")
    insights.append("Employees with overtime have higher resignation probability.")

    return jsonify({
        "attrition_distribution": {"Yes": int(attrition_counts.get("Yes", 0)), "No": int(attrition_counts.get("No", 0))},
        "department_attrition": dept_percentages,
        "salary_attrition": avg_salary_attrition,
        "performance_distribution": {str(k): int(v) for k, v in perf_counts.items()},
        "overtime_impact": overtime_percentages,
        "satisfaction_distribution": {str(k): int(v) for k, v in sat_counts.items()},
        "wlb_distribution": {str(k): int(v) for k, v in wlb_counts.items()},
        "risk_categories": {"High": high, "Medium": medium, "Low": low},
        "predicted_attrition": predicted_attrition,
        "retention_count": retention_count,
        "ai_insights": insights,
        "training_accuracy": float(training_accuracy) if isinstance(training_accuracy, float) else training_accuracy
    })"""

new_analytics = """    
    # --- GLOBAL XAI CALCULATION ---
    shap_vals = explainer.shap_values(all_processed[feature_names])
    if isinstance(shap_vals, list): shap_vals = shap_vals[1]
    elif len(shap_vals.shape) == 3: shap_vals = shap_vals[:, :, 1]
    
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
        
    dept_summaries = {}
    dept_col_vals = df.get("Department", pd.Series(["Unknown"] * len(df))).values
    unique_depts = df["Department"].dropna().unique() if "Department" in df.columns else []
    for d in unique_depts:
        mask = (dept_col_vals == d)
        if mask.sum() == 0: continue
        dept_probs = all_probs[mask]
        dept_shap = shap_vals[mask]
        dept_mean_shap = dept_shap.mean(axis=0) 
        top_dept_idx = np.argsort(dept_mean_shap)[::-1][:3]
        dept_drivers = [translate_feature(feature_names[i], is_risk=True) for i in top_dept_idx if dept_mean_shap[i] > 0]
        rec = "Consider general retention programs."
        if len(top_dept_idx) > 0 and dept_mean_shap[top_dept_idx[0]] > 0:
            rec = get_recommendation(feature_names[top_dept_idx[0]])
            
        dept_summaries[str(d)] = {
            "employees_at_risk": int((dept_probs > 0.5).sum()),
            "avg_risk": float(dept_probs.mean() * 100),
            "main_reasons": dept_drivers,
            "recommendation": rec
        }
        
    org_explanations = []
    for d in top_drivers_org[:5]:
        feat = d["feature"]
        if feat == 'OverTime': org_explanations.append("Overtime is a major attrition driver. Employees working overtime are significantly more likely to leave.")
        elif feat == 'JobSatisfaction': org_explanations.append("Low Job Satisfaction is increasing resignations. Employees with satisfaction scores below average show higher attrition risk.")
        elif feat == 'MonthlyIncome': org_explanations.append("Lower monthly income increases resignation probability. Employees earning below average show greater attrition risk.")
        elif feat == 'WorkLifeBalance': org_explanations.append("Poor work-life balance contributes to employee exits. Many high-risk employees report low work-life balance.")
        elif feat == 'YearsSinceLastPromotion': org_explanations.append("Limited career growth impacts retention. Employees with fewer promotions are more likely to leave.")
        elif feat == 'Age': org_explanations.append("Age is a significant factor, with younger employees showing higher turnover rates.")
        else:
            org_explanations.append(f"{d['label']} is a key factor influencing employee retention.")

    exec_summary = f"The model predicts that {round((predicted_attrition / len(all_probs)) * 100) if len(all_probs)>0 else 0}% of employees are at risk of leaving. "
    top_3_labels = [d['label'].lower() for d in top_drivers_org[:3]]
    if len(top_3_labels) >= 3:
        exec_summary += f"The primary reasons are {', '.join(top_3_labels[:-1])}, and {top_3_labels[-1]}. "
    
    highest_risk_dept = "None"
    if unique_depts.size > 0:
        highest_risk_dept = max(dept_summaries.keys(), key=lambda k: dept_summaries[k]["avg_risk"])
        exec_summary += f"{highest_risk_dept} department requires immediate retention attention."

    insights = []
    insights.append(f"{highest_risk_dept} department has the highest concentration of high-risk employees.")
    if len(top_3_labels) >= 2:
        insights.append(f"Most high-risk employees struggle with {top_3_labels[0]} and {top_3_labels[1]}.")
    insights.append("Addressing these top drivers can significantly improve retention.")

    return jsonify({
        "attrition_distribution": {"Yes": int(attrition_counts.get("Yes", 0)), "No": int(attrition_counts.get("No", 0))},
        "department_attrition": dept_percentages,
        "salary_attrition": avg_salary_attrition,
        "performance_distribution": {str(k): int(v) for k, v in perf_counts.items()},
        "overtime_impact": overtime_percentages,
        "satisfaction_distribution": {str(k): int(v) for k, v in sat_counts.items()},
        "wlb_distribution": {str(k): int(v) for k, v in wlb_counts.items()},
        "risk_categories": {"High": high, "Medium": medium, "Low": low},
        "predicted_attrition": predicted_attrition,
        "retention_count": retention_count,
        "ai_insights": insights,
        "training_accuracy": float(training_accuracy) if isinstance(training_accuracy, float) else training_accuracy,
        "dept_summaries": dept_summaries,
        "org_explanations": org_explanations,
        "exec_summary": exec_summary,
        "top_drivers": top_drivers_org
    })"""
content = content.replace(old_analytics, new_analytics)

with open('app.py', 'w') as f:
    f.write(content)
print("app.py updated successfully.")
