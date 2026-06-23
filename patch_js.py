import re
import sys

# --- Patch charts.js ---
try:
    with open('static/charts.js', 'r') as f:
        charts_content = f.read()
except FileNotFoundError:
    print("charts.js not found.")
    sys.exit(1)

# Add Top Drivers chart and update Org Explanations / Exec Summary
new_charts_code = """        if (document.getElementById('exec-summary-text') && data.exec_summary) {
            document.getElementById('exec-summary-text').textContent = data.exec_summary;
        }
        
        const orgExpList = document.getElementById('org-explanations-list');
        if (orgExpList && data.org_explanations) {
            orgExpList.innerHTML = '';
            data.org_explanations.forEach(exp => {
                const li = document.createElement('li');
                li.style.padding = '12px';
                li.style.background = 'rgba(255,255,255,0.05)';
                li.style.borderRadius = '8px';
                li.style.marginBottom = '8px';
                li.style.borderLeft = '4px solid var(--primary)';
                li.textContent = exp;
                orgExpList.appendChild(li);
            });
        }
        
        const deptList = document.getElementById('dept-summaries-list');
        if (deptList && data.dept_summaries) {
            deptList.innerHTML = '';
            for (const [dept, info] of Object.entries(data.dept_summaries)) {
                const div = document.createElement('div');
                div.style.padding = '16px';
                div.style.background = 'rgba(255,255,255,0.05)';
                div.style.borderRadius = '8px';
                div.innerHTML = `
                    <h4 style="margin-bottom: 8px; color: var(--primary);">${dept}</h4>
                    <p style="font-size: 0.9rem; margin-bottom: 4px;"><strong>At Risk:</strong> ${info.employees_at_risk}</p>
                    <p style="font-size: 0.9rem; margin-bottom: 4px;"><strong>Avg Risk:</strong> ${info.avg_risk.toFixed(1)}%</p>
                    <p style="font-size: 0.9rem; margin-bottom: 8px;"><strong>Main Reasons:</strong> ${info.main_reasons.join(', ')}</p>
                    <p style="font-size: 0.9rem; padding: 8px; background: rgba(16, 185, 129, 0.1); border-left: 3px solid var(--success); border-radius: 4px;"><em>Rec: ${info.recommendation}</em></p>
                `;
                deptList.appendChild(div);
            }
        }
        
        if (data.top_drivers) {
            const labels = data.top_drivers.map(d => d.label);
            const vals = data.top_drivers.map(d => d.importance);
            chartInstances.topDrivers = new Chart(document.getElementById('topDriversChart'), {
                type: 'bar',
                data: {
                    labels: labels,
                    datasets: [{
                        label: 'Relative Importance',
                        data: vals,
                        backgroundColor: 'rgba(59, 130, 246, 0.85)',
                        borderRadius: 6
                    }]
                },
                options: { 
                    indexAxis: 'y', 
                    responsive: true, 
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } }
                }
            });
        }

        // Destroy existing charts
"""
charts_content = charts_content.replace("// Destroy existing charts\n", new_charts_code)

with open('static/charts.js', 'w') as f:
    f.write(charts_content)
print("charts.js updated.")

# --- Patch script.js ---
try:
    with open('static/script.js', 'r') as f:
        script_content = f.read()
except FileNotFoundError:
    print("script.js not found.")
    sys.exit(1)

old_xai_script = """            const slist = document.getElementById('strengths-list');
            const wlist = document.getElementById('weaknesses-list');
            slist.innerHTML = '';
            wlist.innerHTML = '';
            
            resData.strengths.forEach(s => {
                const li = document.createElement('li');
                li.innerHTML = `<strong>${s.feature}</strong>: ${s.actual_value}`;
                slist.appendChild(li);
            });
            
            resData.weaknesses.forEach(w => {
                const li = document.createElement('li');
                li.innerHTML = `<strong>${w.feature}</strong>: ${w.actual_value}`;
                wlist.appendChild(li);
            });"""

new_xai_script = """            const slist = document.getElementById('strengths-list');
            const wlist = document.getElementById('weaknesses-list');
            const whyList = document.getElementById('why-leave-list');
            const hrRec = document.getElementById('hr-recommendation');
            
            slist.innerHTML = '';
            wlist.innerHTML = '';
            whyList.innerHTML = '';
            
            if (resData.why_leave && resData.why_leave.length > 0) {
                resData.why_leave.forEach(reason => {
                    const li = document.createElement('li');
                    li.innerHTML = `• ${reason}`;
                    whyList.appendChild(li);
                });
            } else {
                whyList.innerHTML = '<li>No significant risk factors identified.</li>';
            }
            
            resData.strengths.forEach(s => {
                const li = document.createElement('li');
                li.innerHTML = `✔ ${s}`;
                slist.appendChild(li);
            });
            
            resData.weaknesses.forEach(w => {
                const li = document.createElement('li');
                li.innerHTML = `⚠ ${w}`;
                wlist.appendChild(li);
            });
            
            if (resData.recommendation) {
                hrRec.textContent = resData.recommendation;
            }"""

script_content = script_content.replace(old_xai_script, new_xai_script)

with open('static/script.js', 'w') as f:
    f.write(script_content)
print("script.js updated.")
