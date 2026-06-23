import re
import sys

try:
    with open('templates/index.html', 'r') as f:
        content = f.read()
except FileNotFoundError:
    print("index.html not found.")
    sys.exit(1)

# Add Executive Summary and Why Employees Leave to dashboard
dashboard_title = """<h1 class="page-title">Analytics Dashboard</h1>"""
new_dashboard_top = """<h1 class="page-title">Analytics Dashboard</h1>
                
                <div class="card exec-summary-card" style="margin-bottom: 24px; background: linear-gradient(135deg, rgba(30, 41, 59, 0.8), rgba(59, 130, 246, 0.15)); border-left: 4px solid var(--primary);">
                    <h3 style="margin-bottom: 12px; font-size: 1.4rem;"><i class="fas fa-chart-line"></i> Overall Attrition Insight</h3>
                    <p id="exec-summary-text" style="font-size: 1.15rem; line-height: 1.6; font-weight: 500;">Loading executive summary...</p>
                </div>"""
content = content.replace(dashboard_title, new_dashboard_top)

# Add Org Explanations and Top Drivers Chart before Attrition Distribution
charts_grid_start = """<div class="charts-grid">"""
new_charts_grid_start = """
                <div class="org-xai-section" style="display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-bottom: 32px;">
                    <div class="card">
                        <h3 style="margin-bottom: 16px; font-size: 1.2rem;"><i class="fas fa-question-circle text-primary"></i> Why Employees Are Leaving</h3>
                        <ul id="org-explanations-list" style="list-style: none; padding: 0;">
                            <li style="color: var(--text-muted);">Loading explanations...</li>
                        </ul>
                    </div>
                    <div class="chart-container">
                        <h3>Top Reasons Employees Leave</h3>
                        <div class="chart-wrapper"><canvas id="topDriversChart"></canvas></div>
                    </div>
                </div>
                
                <div class="card dept-xai-section" style="margin-bottom: 32px;">
                    <h3 style="margin-bottom: 16px; font-size: 1.2rem;"><i class="fas fa-building text-success"></i> Department Attrition Summaries</h3>
                    <div id="dept-summaries-list" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 16px;">
                        <!-- JS populated -->
                    </div>
                </div>

                <div class="charts-grid">"""
content = content.replace(charts_grid_start, new_charts_grid_start)

# Update Employee XAI Detail panel
old_xai_card = """<div class="xai-card card">
                            <h3><i class="fas fa-magic"></i> AI Insights (SHAP)</h3>
                            <div class="sw-container">
                                <div class="strengths">
                                    <h4><i class="fas fa-check-circle text-success"></i> Strengths (Retention Factors)</h4>
                                    <ul id="strengths-list"></ul>
                                </div>
                                <div class="weaknesses">
                                    <h4><i class="fas fa-times-circle text-danger"></i> Weaknesses (Risk Factors)</h4>
                                    <ul id="weaknesses-list"></ul>
                                </div>
                            </div>
                        </div>"""

new_xai_card = """<div class="xai-card card" style="margin-top: 20px;">
                            <h3 style="margin-bottom: 16px;"><i class="fas fa-robot text-primary"></i> Why This Employee May Leave</h3>
                            <ul id="why-leave-list" style="list-style: none; padding: 12px; background: rgba(239, 68, 68, 0.1); border-left: 4px solid var(--danger); border-radius: 8px; margin-bottom: 20px;">
                            </ul>
                            
                            <div class="sw-container" style="margin-top: 0;">
                                <div class="strengths">
                                    <h4><i class="fas fa-check-circle text-success"></i> Positive Factors</h4>
                                    <ul id="strengths-list"></ul>
                                </div>
                                <div class="weaknesses">
                                    <h4><i class="fas fa-exclamation-triangle text-warning"></i> Areas of Concern</h4>
                                    <ul id="weaknesses-list"></ul>
                                </div>
                            </div>
                            
                            <div style="margin-top: 24px; padding: 16px; background: rgba(59, 130, 246, 0.1); border-radius: 8px; border-left: 4px solid var(--primary);">
                                <h4 style="margin-bottom: 8px;"><i class="fas fa-user-md text-primary"></i> HR Recommendation</h4>
                                <p id="hr-recommendation" style="font-weight: 500;">Analyzing...</p>
                            </div>
                        </div>"""
content = content.replace(old_xai_card, new_xai_card)

with open('templates/index.html', 'w') as f:
    f.write(content)
print("index.html updated successfully.")
