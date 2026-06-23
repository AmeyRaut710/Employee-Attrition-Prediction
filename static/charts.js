document.addEventListener('DOMContentLoaded', () => {
    
    // Set default Chart.js configuration for dark theme
    Chart.defaults.color = '#94a3b8';
    Chart.defaults.borderColor = 'rgba(255, 255, 255, 0.1)';
    Chart.defaults.font.family = "'Inter', sans-serif";
    
    let chartInstances = {};

    function fetchAndRender() {
        fetch('/analytics')
            .then(res => {
                if (!res.ok) throw new Error('No dataset');
                return res.json();
            })
            .then(data => {
                renderDashboard(data);
            })
            .catch(e => { 
                console.log("Waiting for dataset upload for charts or error occurred: ", e);
                const execSummary = document.getElementById('exec-summary-text');
                if (execSummary) execSummary.textContent = "Please upload a dataset to view analytics.";
                const insightsList = document.getElementById('ai-insights-list');
                if (insightsList) insightsList.innerHTML = `<li style="padding: 12px; background: rgba(255,255,255,0.05); border-radius: 8px; margin-bottom: 8px; border-left: 4px solid var(--warning);">Awaiting dataset...</li>`;
                const orgExpList = document.getElementById('org-explanations-list');
                if (orgExpList) orgExpList.innerHTML = `<li>Awaiting dataset...</li>`;
            });
    }

    window.refreshCharts = fetchAndRender;
    fetchAndRender();

    function createChartContainer(id, title, gridElement) {
        const container = document.createElement('div');
        container.className = 'chart-container';
        const h3 = document.createElement('h3');
        h3.textContent = title;
        const wrapper = document.createElement('div');
        wrapper.className = 'chart-wrapper';
        const canvas = document.createElement('canvas');
        canvas.id = id;
        wrapper.appendChild(canvas);
        container.appendChild(h3);
        container.appendChild(wrapper);
        gridElement.appendChild(container);
        return canvas;
    }

    function renderDashboard(data) {
        // Update top metrics
        const total = Object.values(data.attrition_distribution || {}).reduce((a, b) => a + b, 0);
        if(document.getElementById('total-emp-count')) document.getElementById('total-emp-count').textContent = total;
        
        if (document.getElementById('high-risk-count') && data.risk_categories) {
            const pct = total > 0 ? ((data.risk_categories.High / total) * 100).toFixed(1) : 0;
            document.getElementById('high-risk-count').textContent = `${pct}%`;
        }
        if (document.getElementById('medium-risk-count') && data.risk_categories) {
            const pct = total > 0 ? ((data.risk_categories.Medium / total) * 100).toFixed(1) : 0;
            document.getElementById('medium-risk-count').textContent = `${pct}%`;
        }
        if (document.getElementById('low-risk-count') && data.risk_categories) {
            const pct = total > 0 ? ((data.risk_categories.Low / total) * 100).toFixed(1) : 0;
            document.getElementById('low-risk-count').textContent = `${pct}%`;
        }
        
        if (document.getElementById('predicted-attrition-count')) {
            document.getElementById('predicted-attrition-count').textContent = data.predicted_attrition;
        }
        if (document.getElementById('retention-count')) {
            document.getElementById('retention-count').textContent = data.retention_count;
        }
        
        if (document.getElementById('model-accuracy')) {
            document.getElementById('model-accuracy').textContent = data.training_accuracy !== "N/A" ? (data.training_accuracy * 100).toFixed(1) + '%' : "N/A";
        }

        const insightsList = document.getElementById('ai-insights-list');
        if (data.ai_insights && insightsList) {
            insightsList.innerHTML = '';
            data.ai_insights.forEach(insight => {
                const li = document.createElement('li');
                li.style.padding = '12px';
                li.style.background = 'rgba(255,255,255,0.05)';
                li.style.borderRadius = '8px';
                li.style.marginBottom = '8px';
                li.style.borderLeft = '4px solid var(--warning)';
                li.innerHTML = insight;
                insightsList.appendChild(li);
            });
        }

        if (document.getElementById('exec-summary-text') && data.exec_summary) {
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
                    <p style="font-size: 0.9rem; padding: 8px; background: rgba(16, 185, 129, 0.1); border-left: 3px solid var(--success); border-radius: 4px;"><em>Rec: ${info.recommendation}</em></p>
                `;
                deptList.appendChild(div);
            }
        }
        
        // Destroy existing charts
        Object.values(chartInstances).forEach(chart => chart.destroy());
        chartInstances = {};

        if (data.top_drivers && document.getElementById('topDriversChart')) {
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

        const grid = document.getElementById('dynamic-charts-grid');
        if (grid) {
            grid.innerHTML = '';
            
            // 1. Target Distribution
            if(data.attrition_distribution) {
                const cvs = createChartContainer('targetChart', 'Target Distribution', grid);
                chartInstances.targetChart = new Chart(cvs, {
                    type: 'doughnut',
                    data: {
                        labels: Object.keys(data.attrition_distribution),
                        datasets: [{
                            data: Object.values(data.attrition_distribution),
                            backgroundColor: ['rgba(16, 185, 129, 0.85)', 'rgba(239, 68, 68, 0.85)', 'rgba(245, 158, 11, 0.85)', 'rgba(59, 130, 246, 0.85)'],
                            borderWidth: 0
                        }]
                    },
                    options: { cutout: '70%', responsive: true, maintainAspectRatio: false }
                });
            }

            // 2. Risk Categories
            if(data.risk_categories) {
                const cvs = createChartContainer('riskDistChart', 'Risk Categories', grid);
                chartInstances.riskDist = new Chart(cvs, {
                    type: 'bar',
                    data: {
                        labels: ['High', 'Medium', 'Low'],
                        datasets: [{
                            label: 'Employees',
                            data: [data.risk_categories.High, data.risk_categories.Medium, data.risk_categories.Low],
                            backgroundColor: ['rgba(239, 68, 68, 0.85)', 'rgba(245, 158, 11, 0.85)', 'rgba(16, 185, 129, 0.85)'],
                            borderRadius: 6
                        }]
                    },
                    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } }
                });
            }

            // Categorical Charts
            let colorIdx = 0;
            const bgColors = ['rgba(59, 130, 246, 0.85)', 'rgba(139, 92, 246, 0.85)', 'rgba(236, 72, 153, 0.85)'];
            if(data.cat_charts) {
                for(const [colName, counts] of Object.entries(data.cat_charts)) {
                    const cvs = createChartContainer('catChart_' + colorIdx, colName + ' Distribution', grid);
                    chartInstances['catChart_' + colorIdx] = new Chart(cvs, {
                        type: 'bar',
                        data: {
                            labels: Object.keys(counts),
                            datasets: [{
                                label: 'Count',
                                data: Object.values(counts),
                                backgroundColor: bgColors[colorIdx % bgColors.length],
                                borderRadius: 6
                            }]
                        },
                        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } }
                    });
                    colorIdx++;
                }
            }

            // Numerical Charts
            if(data.num_charts) {
                let nIdx = 0;
                for(const [colName, avgs] of Object.entries(data.num_charts)) {
                    const cvs = createChartContainer('numChart_' + nIdx, 'Avg ' + colName + ' by Target', grid);
                    chartInstances['numChart_' + nIdx] = new Chart(cvs, {
                        type: 'bar',
                        data: {
                            labels: Object.keys(avgs),
                            datasets: [{
                                label: 'Average',
                                data: Object.values(avgs),
                                backgroundColor: ['rgba(239, 68, 68, 0.85)', 'rgba(16, 185, 129, 0.85)'],
                                borderRadius: 6
                            }]
                        },
                        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } }
                    });
                    nIdx++;
                }
            }
        }
    }
});
