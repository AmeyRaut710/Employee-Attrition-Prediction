document.addEventListener('DOMContentLoaded', () => {
    // Navigation
    const navDashboard = document.getElementById('nav-dashboard');
    const navUpload = document.getElementById('nav-upload');
    const navDirectory = document.getElementById('nav-directory');
    const viewDashboard = document.getElementById('dashboard-view');
    const viewUpload = document.getElementById('upload-view');
    const viewDirectory = document.getElementById('directory-view');

    function switchView(activeNav, activeView) {
        if (activeNav.classList.contains('disabled-nav')) return;
        [navDashboard, navUpload, navDirectory].forEach(n => n.classList.remove('active'));
        [viewDashboard, viewUpload, viewDirectory].forEach(v => v.style.display = 'none');
        activeNav.classList.add('active');
        activeView.style.display = 'block';
    }

    navDashboard.addEventListener('click', (e) => { e.preventDefault(); switchView(navDashboard, viewDashboard); });
    navUpload.addEventListener('click', (e) => { e.preventDefault(); switchView(navUpload, viewUpload); });
    navDirectory.addEventListener('click', (e) => { e.preventDefault(); switchView(navDirectory, viewDirectory); });

    // Employee Directory Logic
    const employeeListEl = document.getElementById('employee-list');
    const searchInput = document.getElementById('employee-search');
    const deptFilter = document.getElementById('dept-filter');
    const riskFilter = document.getElementById('risk-filter');
    const attritionFilter = document.getElementById('attrition-filter');
    let allEmployees = [];

    // Fetch employees
    fetch('/employees')
        .then(res => {
            if (!res.ok) throw new Error('No dataset');
            return res.json();
        })
        .then(data => {
            allEmployees = data;
            renderEmployeeList(data);
            
            // Unlock UI if data exists
            document.querySelectorAll('.disabled-nav').forEach(el => el.classList.remove('disabled-nav'));
        })
        .catch(e => { console.log("Waiting for dataset upload."); });

    function renderEmployeeList(employees) {
        employeeListEl.innerHTML = '';
        employees.forEach(emp => {
            const el = document.createElement('div');
            el.className = 'emp-list-item';
            el.innerHTML = `
                <div class="avatar">${emp.letter}</div>
                <div class="emp-info">
                    <h4>${emp.name}</h4>
                    <p>${emp.department}</p>
                    <span class="risk-badge ${emp.risk_level.toLowerCase()}">${emp.risk_level} Risk</span>
                </div>
            `;
            el.addEventListener('click', () => {
                document.querySelectorAll('.emp-list-item').forEach(i => i.classList.remove('selected'));
                el.classList.add('selected');
                loadEmployeeProfile(emp.id);
            });
            employeeListEl.appendChild(el);
        });
    }

    // Filtering
    function filterEmployees() {
        const query = searchInput.value.toLowerCase();
        const dept = deptFilter.value;
        const risk = riskFilter.value;
        const attrition = attritionFilter.value;
        
        const filtered = allEmployees.filter(emp => {
            const matchesSearch = emp.name.toLowerCase().includes(query) || emp.id.toString().includes(query);
            const matchesDept = dept === 'all' || emp.department === dept;
            const matchesRisk = risk === 'all' || emp.risk_level === risk;
            const matchesAttrition = attrition === 'all' || emp.attrition === attrition;
            return matchesSearch && matchesDept && matchesRisk && matchesAttrition;
        });
        renderEmployeeList(filtered);
    }

    searchInput.addEventListener('input', filterEmployees);
    deptFilter.addEventListener('change', filterEmployees);
    riskFilter.addEventListener('change', filterEmployees);
    attritionFilter.addEventListener('change', filterEmployees);

    // Profile Loading
    const detailPanel = document.getElementById('employee-detail-panel');
    const emptyPanel = document.getElementById('employee-detail-empty');

    function loadEmployeeProfile(id) {
        emptyPanel.style.display = 'none';
        detailPanel.style.display = 'flex';
        
        // Fetch details
        fetch(`/employee/${id}`)
            .then(res => res.json())
            .then(data => {
                document.getElementById('detail-avatar').textContent = data.name.charAt(0);
                document.getElementById('detail-name').textContent = data.name;
                document.getElementById('detail-role').textContent = "Profile details";
                
                const statsContainer = document.getElementById('profile-stats-container');
                if(statsContainer) {
                    statsContainer.innerHTML = '';
                    for(const [key, value] of Object.entries(data.attributes || {})) {
                        const stat = document.createElement('div');
                        stat.className = 'stat';
                        const formattedKey = key.replace(/([A-Z])/g, ' $1').trim();
                        stat.innerHTML = `<span>${formattedKey}:</span> <strong>${value}</strong>`;
                        statsContainer.appendChild(stat);
                    }
                }
                
                // Fetch prediction
                fetchPrediction(id);
            });
    }

    function fetchPrediction(id) {
        const riskCircle = document.getElementById('risk-circle');
        const riskPercentage = document.getElementById('risk-percentage');
        const riskLabel = document.getElementById('risk-label');
        const strengthsList = document.getElementById('strengths-list');
        const weaknessesList = document.getElementById('weaknesses-list');
        const whyLeaveList = document.getElementById('why-leave-list');
        const hrRecommendation = document.getElementById('hr-recommendation');

        riskPercentage.textContent = '...';
        riskLabel.textContent = 'Analyzing...';
        riskCircle.className = 'risk-circle';
        strengthsList.innerHTML = '';
        weaknessesList.innerHTML = '';
        whyLeaveList.innerHTML = '';
        hrRecommendation.textContent = 'Analyzing...';

        fetch('/predict', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({id: id})
        })
        .then(res => res.json())
        .then(data => {
            const prob = Math.round(data.probability * 100);
            riskPercentage.textContent = prob + '%';
            riskLabel.textContent = data.risk_level + ' Risk';
            
            riskCircle.classList.add(data.risk_level.toLowerCase());

            // Render Strengths
            data.strengths.forEach(s => {
                const li = document.createElement('li');
                li.innerHTML = `<strong>${s.feature}:</strong> ${s.actual_value}`;
                strengthsList.appendChild(li);
            });
            if(data.strengths.length === 0) strengthsList.innerHTML = '<li>No significant retention factors identified.</li>';

            // Render Weaknesses
            data.weaknesses.forEach(w => {
                const li = document.createElement('li');
                li.innerHTML = `<strong>${w.feature}:</strong> ${w.actual_value}`;
                weaknessesList.appendChild(li);
            });
            if(data.weaknesses.length === 0) weaknessesList.innerHTML = '<li>No significant risk factors identified.</li>';

            // Render Why Leave
            data.why_leave.forEach(w => {
                const li = document.createElement('li');
                li.innerHTML = `<i class="fas fa-times-circle text-danger" style="margin-right: 8px;"></i> ${w}`;
                whyLeaveList.appendChild(li);
            });
            if(data.why_leave.length === 0) {
                whyLeaveList.innerHTML = '<li><i class="fas fa-check-circle text-success" style="margin-right: 8px;"></i> No major risk factors.</li>';
            }

            // Render Recommendation
            hrRecommendation.textContent = data.recommendation;
        });
    }

    // Export Dropdown
    const exportBtn = document.getElementById('export-menu-btn');
    const exportMenu = document.getElementById('export-menu');
    
    exportBtn.addEventListener('click', () => {
        exportMenu.style.display = exportMenu.style.display === 'none' ? 'block' : 'none';
    });
    
    document.addEventListener('click', (e) => {
        if (!e.target.closest('.export-dropdown')) {
            exportMenu.style.display = 'none';
        }
    });

    // PDF Export Logic
    function exportReport(elementId, filename) {
        const element = document.getElementById(elementId);
        if(!element || element.style.display === 'none') {
            alert('Please navigate to the view you want to export first.');
            return;
        }
        exportMenu.style.display = 'none';
        
        // Hide UI elements we don't want in PDF
        const oldBodyBg = document.body.style.backgroundColor;
        document.body.style.backgroundColor = '#ffffff';
        const elsToHide = document.querySelectorAll('.list-filters, .sidebar');
        elsToHide.forEach(el => el.style.display = 'none');
        
        const opt = {
            margin:       0.5,
            filename:     filename,
            image:        { type: 'jpeg', quality: 0.98 },
            html2canvas:  { scale: 2, useCORS: true, logging: false },
            jsPDF:        { unit: 'in', format: 'a4', orientation: 'landscape' }
        };
        
        html2pdf().set(opt).from(element).save().then(() => {
            document.body.style.backgroundColor = oldBodyBg;
            elsToHide.forEach(el => el.style.display = '');
        });
    }

    document.getElementById('export-attrition-btn').addEventListener('click', () => {
        exportReport('directory-view', 'Employee_Attrition_Report.pdf');
    });
    
    document.getElementById('export-dept-btn').addEventListener('click', () => {
        // Just exporting the dashboard for now, could be customized
        exportReport('dashboard-view', 'Department_Analysis_Report.pdf');
    });
    
    document.getElementById('export-overall-btn').addEventListener('click', () => {
        exportReport('dashboard-view', 'Overall_Analytics_Report.pdf');
    });

    // Upload Logic
    const fileInput = document.getElementById('file-input');
    const dropZone = document.getElementById('drop-zone');
    const progressContainer = document.getElementById('upload-progress-container');
    const progressBar = document.getElementById('upload-progress-bar');
    const uploadStatus = document.getElementById('upload-status');
    const uploadSuccess = document.getElementById('upload-success');
    const uploadError = document.getElementById('upload-error');
    const errorText = document.getElementById('upload-error-text');

    fileInput.addEventListener('change', handleFileUpload);
    
    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });
    
    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('dragover');
    });
    
    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        if (e.dataTransfer.files.length) {
            fileInput.files = e.dataTransfer.files;
            handleFileUpload();
        }
    });

    function handleFileUpload() {
        if (!fileInput.files.length) return;
        const file = fileInput.files[0];
        
        uploadSuccess.style.display = 'none';
        uploadError.style.display = 'none';
        progressContainer.style.display = 'block';
        progressBar.style.width = '0%';
        uploadStatus.textContent = 'Uploading and processing dataset...';
        
        // Simulate progress for UI feedback
        let progress = 0;
        const interval = setInterval(() => {
            progress += 5;
            if (progress <= 90) progressBar.style.width = progress + '%';
        }, 100);

        const formData = new FormData();
        formData.append('file', file);

        fetch('/upload', {
            method: 'POST',
            body: formData
        })
        .then(res => res.json().then(data => ({status: res.status, body: data})))
        .then(res => {
            clearInterval(interval);
            progressBar.style.width = '100%';
            
            if (res.status === 200) {
                uploadStatus.textContent = 'Done!';
                setTimeout(() => {
                    progressContainer.style.display = 'none';
                    uploadSuccess.style.display = 'block';
                    
                    // Unlock UI
                    document.querySelectorAll('.disabled-nav').forEach(el => el.classList.remove('disabled-nav'));
                    
                    // Reload data
                    fetch('/employees').then(r => r.json()).then(data => {
                        allEmployees = data;
                        renderEmployeeList(data);
                    });
                    // Refresh charts (dispatch an event or call global if accessible)
                    if(window.refreshCharts) window.refreshCharts();
                    
                    // Switch to dashboard
                    switchView(navDashboard, viewDashboard);
                }, 500);
            } else {
                progressContainer.style.display = 'none';
                uploadError.style.display = 'block';
                errorText.textContent = res.body.error || 'Upload failed.';
            }
        })
        .catch(err => {
            clearInterval(interval);
            progressContainer.style.display = 'none';
            uploadError.style.display = 'block';
            errorText.textContent = 'Network error during upload.';
        });
    }
});