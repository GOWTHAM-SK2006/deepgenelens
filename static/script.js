// ===== DOM ELEMENTS =====
const markersForm = document.getElementById('markers-form');
const dnaInput = document.getElementById('dna-input');
const dnaDropZone = document.getElementById('dna-drop-zone');
const dnaFilename = document.getElementById('dna-filename');
const analyzeBtn = document.getElementById('analyze-btn');
const welcomeCard = document.getElementById('welcome-card');
const resultsCard = document.getElementById('results-card');
const loadingOverlay = document.getElementById('loading-overlay');
const loadingText = document.getElementById('loading-text');
const loadingFill = document.getElementById('loading-fill');
const historyPanel = document.getElementById('history-panel');
const historyBtn = document.getElementById('history-btn');
const historyClose = document.getElementById('history-close');
const historyList = document.getElementById('history-list');
const downloadPdfBtn = document.getElementById('download-pdf');
const newAnalysisBtn = document.getElementById('new-analysis');

let shapChart = null;
let uploadedDnaData = null;
let uploadedDnaSequence = null;
let lastResult = null;

// ===== RANGE SLIDERS =====
document.querySelectorAll('input[type="range"]').forEach(r => {
    const valSpan = r.parentElement.querySelector('.range-val');
    if (valSpan) {
        r.addEventListener('input', () => { valSpan.textContent = r.value; });
    }
});

// ===== DNA UPLOAD =====
dnaDropZone.addEventListener('click', () => dnaInput.click());
dnaDropZone.addEventListener('dragover', e => {
    e.preventDefault(); dnaDropZone.style.borderColor = 'var(--primary)';
});
dnaDropZone.addEventListener('dragleave', () => {
    dnaDropZone.style.borderColor = 'var(--glass-border)';
});
dnaDropZone.addEventListener('drop', e => {
    e.preventDefault(); dnaDropZone.style.borderColor = 'var(--glass-border)';
    handleDnaFile(e.dataTransfer.files[0]);
});
dnaInput.addEventListener('change', e => handleDnaFile(e.target.files[0]));

function handleDnaFile(file) {
    if (!file) return;
    dnaFilename.textContent = `✓ Attached: ${file.name}`;
    dnaFilename.style.color = 'var(--success)';
    dnaDropZone.classList.add('dna-attached');

    const reader = new FileReader();
    reader.onload = e => {
        const text = e.target.result;
        if (text.startsWith('>') || text.length > 500) {
            uploadedDnaSequence = text;
            uploadedDnaData = null;
        } else {
            uploadedDnaData = {};
            if (text.includes('rs7903146')) uploadedDnaData['rs7903146'] = text.includes('TT') ? 'TT' : 'CT';
            if (text.includes('rs12255372')) uploadedDnaData['rs12255372'] = 'GT';
            if (text.includes('rs5219')) uploadedDnaData['rs5219'] = 'GG';
            uploadedDnaSequence = null;
        }
    };
    reader.readAsText(file);
}

// ===== LOADING ANIMATION =====
const loadingMessages = [
    "Initializing multi-disease ensemble model",
    "Parsing genomic markers...",
    "Running XGBoost classifier...",
    "Activating neural network...",
    "Computing SHAP feature importance...",
    "Scanning for DNA mutations...",
    "Calibrating confidence scores...",
    "Generating diagnosis report..."
];

function showLoading() {
    loadingOverlay.classList.add('active');
    loadingFill.style.width = '0%';
    let step = 0;
    const interval = setInterval(() => {
        step++;
        const pct = Math.min(step * 12, 90);
        loadingFill.style.width = pct + '%';
        loadingText.textContent = loadingMessages[step % loadingMessages.length];
        if (step >= 8) clearInterval(interval);
    }, 400);
    return interval;
}

function hideLoading(interval) {
    clearInterval(interval);
    loadingFill.style.width = '100%';
    setTimeout(() => loadingOverlay.classList.remove('active'), 400);
}

// ===== FORM SUBMISSION =====
markersForm.addEventListener('submit', async e => {
    e.preventDefault();
    analyzeBtn.disabled = true;

    const payload = {
        patient_name: document.getElementById('patient-name').value || 'Patient',
        age: parseInt(document.getElementById('age').value),
        bmi: parseFloat(document.getElementById('bmi').value),
        systolic_bp_proxy: parseFloat(document.getElementById('systolic').value),
        diastolic_bp_proxy: parseFloat(document.getElementById('diastolic').value),
        physical_activity_level: parseFloat(document.getElementById('activity_level').value),
        sleep_quality_score: parseFloat(document.getElementById('sleep_quality_score').value),
        stress_level: parseFloat(document.getElementById('stress_level').value),
        dietary_glycemic_index_avg: parseFloat(document.getElementById('dietary_gi').value),
        family_history_score: parseFloat(document.getElementById('family_history').value),
        hydration_index: 0.75,
        screen_time_hours: parseFloat(document.getElementById('screen_time').value),
        dna_data: uploadedDnaData,
        raw_dna_sequence: uploadedDnaSequence
    };

    const loadInterval = showLoading();

    try {
        const res = await fetch('/api/v1/diagnose', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (!res.ok) throw new Error('Neural Core Error: ' + res.status);
        const result = await res.json();
        lastResult = { ...result, patient_name: payload.patient_name };
        hideLoading(loadInterval);
        setTimeout(() => displayResults(result, payload.patient_name), 500);
        saveToHistory(result, payload.patient_name);
    } catch (err) {
        hideLoading(loadInterval);
        alert('Error: ' + err.message);
    } finally {
        analyzeBtn.disabled = false;
    }
});

// ===== DISPLAY RESULTS =====
function displayResults(data, patientName) {
    welcomeCard.classList.add('hidden');
    resultsCard.classList.remove('hidden');

    // Primary Diagnosis
    document.getElementById('primary-disease').textContent = data.primary_diagnosis;
    const scoreVal = Math.round(data.primary_risk_score * 100);
    document.getElementById('risk-percent').textContent = scoreVal + '%';
    document.getElementById('risk-label').textContent = data.primary_risk_level;
    document.getElementById('confidence-val').textContent = Math.round(data.confidence_score * 100) + '%';

    // Score ring animation
    const ring = document.getElementById('score-ring');
    const circumference = 327;
    const offset = circumference - (circumference * data.primary_risk_score);
    setTimeout(() => { ring.style.strokeDashoffset = offset; }, 100);

    // Color by risk
    const color = scoreVal > 70 ? '#ff4b2b' : scoreVal > 30 ? '#ffd200' : '#00e676';
    ring.style.stroke = color;
    document.getElementById('risk-percent').style.color = color;
    document.getElementById('risk-label').style.color = color;

    // DNA Mutation Visualizer
    const dnaCard = document.getElementById('dna-viz-card');
    if (data.dna_sequence && data.dna_sequence.length > 0) {
        dnaCard.style.display = 'block';
        renderDnaSequence(data.dna_sequence, data.mutations);
    } else {
        dnaCard.style.display = 'none';
    }

    // Multi-Disease Dashboard
    renderDiseaseBars(data.diseases);

    // Explainable AI Reasons
    const reasonsList = document.getElementById('reasons-list');
    reasonsList.innerHTML = '';
    data.reasons.forEach((reason, i) => {
        const li = document.createElement('li');
        li.textContent = reason;
        li.style.animationDelay = (i * 0.1) + 's';
        reasonsList.appendChild(li);
    });

    // SHAP Chart
    renderShapChart(data.top_features);

    // Recommendation
    document.getElementById('recommendation-box').textContent = data.recommendation;
}

// ===== DNA MUTATION VISUALIZER =====
function renderDnaSequence(sequence, mutations) {
    const container = document.getElementById('dna-sequence-display');
    container.innerHTML = '';

    // Build mutation position set
    const mutPositions = new Map();
    mutations.forEach(m => {
        for (let i = m.position; i < m.position + m.length; i++) {
            mutPositions.set(i, m);
        }
    });

    // Render each nucleotide
    const frag = document.createDocumentFragment();
    const seq = sequence.toUpperCase().replace(/[^ATGC]/g, '');
    const displayLen = Math.min(seq.length, 400);

    for (let i = 0; i < displayLen; i++) {
        const span = document.createElement('span');
        span.className = 'nuc';
        span.textContent = seq[i];
        const nucClass = 'nuc-' + seq[i].toLowerCase();
        span.classList.add(nucClass);
        if (mutPositions.has(i)) {
            span.classList.add('nuc-mut');
            span.title = `${mutPositions.get(i).pattern} — ${mutPositions.get(i).disease} (${mutPositions.get(i).significance})`;
        }
        frag.appendChild(span);
    }
    container.appendChild(frag);

    // Mutation summary
    const summary = document.getElementById('mutation-summary');
    summary.innerHTML = '';
    const unique = [];
    const seen = new Set();
    mutations.forEach(m => {
        const key = m.pattern + m.position;
        if (!seen.has(key)) { seen.add(key); unique.push(m); }
    });

    unique.slice(0, 8).forEach(m => {
        const div = document.createElement('div');
        div.className = 'mut-item';
        const badgeClass = m.significance === 'Pathogenic' ? 'mut-pathogenic' :
            m.significance === 'Benign' ? 'mut-benign' :
            m.significance === 'VUS' ? 'mut-vus' : 'mut-likely';
        div.innerHTML = `
            <span class="mut-badge ${badgeClass}">${m.significance}</span>
            <span style="font-family:var(--font-mono);color:var(--primary)">${m.pattern}</span>
            <span style="color:var(--text-dim)">pos ${m.position} — ${m.disease} (${m.type})</span>
        `;
        summary.appendChild(div);
    });
}

// ===== MULTI-DISEASE BARS =====
function renderDiseaseBars(diseases) {
    const container = document.getElementById('disease-bars');
    container.innerHTML = '';
    diseases.forEach((d, i) => {
        const pct = Math.round(d.risk_score * 100);
        const color = pct > 70 ? '#ff4b2b' : pct > 30 ? '#ffd200' : '#00e676';
        const div = document.createElement('div');
        div.className = 'disease-bar-item';
        div.innerHTML = `
            <span class="disease-bar-icon">${d.icon}</span>
            <div class="disease-bar-info">
                <div class="disease-bar-name">
                    <span>${d.disease}</span>
                    <span class="disease-bar-percent" style="color:${color}">${pct}%</span>
                </div>
                <div class="disease-bar-bg">
                    <div class="disease-bar-fill" style="background:linear-gradient(90deg,${color},${color}88);" id="bar-${i}"></div>
                </div>
            </div>
        `;
        container.appendChild(div);
        setTimeout(() => {
            document.getElementById(`bar-${i}`).style.width = pct + '%';
        }, 200 + i * 150);
    });
}

// ===== SHAP CHART =====
function renderShapChart(features) {
    const labels = features.map(f => f.feature_name.replace(/_/g, ' ').toUpperCase());
    const impacts = features.map(f => f.impact);

    if (shapChart) shapChart.destroy();
    const ctx = document.getElementById('shap-chart').getContext('2d');
    shapChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels,
            datasets: [{
                data: impacts,
                backgroundColor: impacts.map(v => v > 0 ? 'rgba(255,75,43,0.35)' : 'rgba(0,242,254,0.35)'),
                borderColor: impacts.map(v => v > 0 ? '#ff4b2b' : '#00f2fe'),
                borderWidth: 2, borderRadius: 8, borderSkipped: false,
            }]
        },
        options: {
            indexAxis: 'y', responsive: true,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(0,0,0,0.85)',
                    titleFont: { family: 'Outfit', size: 13 },
                    bodyFont: { family: 'Inter', size: 11 }
                }
            },
            scales: {
                x: { grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: 'rgba(255,255,255,0.4)', font: { family: 'Inter', size: 10 } } },
                y: { grid: { display: false }, ticks: { color: '#fff', font: { family: 'Outfit', weight: '600', size: 10 } } }
            },
            animation: { duration: 1500, easing: 'easeOutQuart' }
        }
    });
}

// ===== PDF REPORT =====
downloadPdfBtn.addEventListener('click', () => {
    if (!lastResult) return;
    const { jsPDF } = window.jspdf;
    const doc = new jsPDF();
    const r = lastResult;
    const margin = 20;
    let y = 20;

    // Header
    doc.setFillColor(10, 14, 23);
    doc.rect(0, 0, 210, 40, 'F');
    doc.setTextColor(0, 242, 254);
    doc.setFontSize(22);
    doc.setFont('helvetica', 'bold');
    doc.text('DeepGeneLens AI', margin, y + 8);
    doc.setFontSize(9);
    doc.setTextColor(150, 150, 150);
    doc.text('Multi-Disease Genomic Diagnostic Report', margin, y + 16);
    doc.text(`Generated: ${new Date().toLocaleString()}`, margin, y + 22);
    doc.text(`Model: ${r.model_version}`, 140, y + 22);

    y = 50;
    doc.setDrawColor(0, 242, 254);
    doc.line(margin, y, 190, y);

    // Patient Info
    y += 10;
    doc.setTextColor(0, 0, 0);
    doc.setFontSize(14);
    doc.setFont('helvetica', 'bold');
    doc.text('Patient Information', margin, y);
    y += 8;
    doc.setFontSize(10);
    doc.setFont('helvetica', 'normal');
    doc.text(`Name: ${r.patient_name || 'N/A'}`, margin, y);

    // Primary Diagnosis
    y += 14;
    doc.setFontSize(14);
    doc.setFont('helvetica', 'bold');
    doc.text('Primary Diagnosis', margin, y);
    y += 8;
    doc.setFontSize(11);
    doc.text(`Disease: ${r.primary_diagnosis}`, margin, y);
    y += 7;
    doc.text(`Risk Score: ${Math.round(r.primary_risk_score * 100)}%`, margin, y);
    doc.text(`Risk Level: ${r.primary_risk_level}`, 100, y);
    y += 7;
    doc.text(`Confidence: ${Math.round(r.confidence_score * 100)}%`, margin, y);

    // Multi-Disease
    y += 14;
    doc.setFontSize(14);
    doc.setFont('helvetica', 'bold');
    doc.text('Multi-Disease Risk Assessment', margin, y);
    y += 8;
    doc.setFontSize(10);
    doc.setFont('helvetica', 'normal');
    r.diseases.forEach(d => {
        const pct = Math.round(d.risk_score * 100);
        const barW = pct * 0.8;
        doc.setFillColor(pct > 70 ? 255 : pct > 30 ? 255 : 0, pct > 70 ? 75 : pct > 30 ? 210 : 230, pct > 70 ? 43 : pct > 30 ? 0 : 118);
        doc.rect(80, y - 4, barW, 5, 'F');
        doc.setTextColor(0, 0, 0);
        doc.text(`${d.disease}`, margin, y);
        doc.text(`${pct}%`, 165, y);
        y += 9;
    });

    // Mutations
    if (r.mutations && r.mutations.length > 0) {
        y += 6;
        doc.setFontSize(14);
        doc.setFont('helvetica', 'bold');
        doc.text('DNA Mutations Detected', margin, y);
        y += 8;
        doc.setFontSize(9);
        doc.setFont('helvetica', 'normal');
        r.mutations.slice(0, 6).forEach(m => {
            doc.text(`• ${m.pattern} at pos ${m.position} — ${m.disease} [${m.significance}]`, margin, y);
            y += 6;
        });
    }

    // Reasons
    y += 6;
    if (y > 240) { doc.addPage(); y = 20; }
    doc.setFontSize(14);
    doc.setFont('helvetica', 'bold');
    doc.text('AI Explanation', margin, y);
    y += 8;
    doc.setFontSize(9);
    doc.setFont('helvetica', 'normal');
    r.reasons.forEach(reason => {
        if (y > 275) { doc.addPage(); y = 20; }
        const lines = doc.splitTextToSize(`• ${reason}`, 170);
        doc.text(lines, margin, y);
        y += lines.length * 5 + 2;
    });

    // Recommendation
    y += 6;
    if (y > 250) { doc.addPage(); y = 20; }
    doc.setFontSize(14);
    doc.setFont('helvetica', 'bold');
    doc.text('Clinical Recommendation', margin, y);
    y += 8;
    doc.setFontSize(10);
    doc.setFont('helvetica', 'normal');
    const recLines = doc.splitTextToSize(r.recommendation, 170);
    doc.text(recLines, margin, y);

    // Footer
    const pageCount = doc.internal.getNumberOfPages();
    for (let i = 1; i <= pageCount; i++) {
        doc.setPage(i);
        doc.setFontSize(7);
        doc.setTextColor(150);
        doc.text('DeepGeneLens AI — Confidential Medical Report — For clinical reference only', margin, 290);
    }

    doc.save(`DeepGeneLens_Report_${(r.patient_name || 'patient').replace(/\s+/g, '_')}.pdf`);
});

// ===== NEW ANALYSIS =====
newAnalysisBtn.addEventListener('click', () => {
    resultsCard.classList.add('hidden');
    welcomeCard.classList.remove('hidden');
    lastResult = null;
});

// ===== HISTORY =====
historyBtn.addEventListener('click', () => {
    historyPanel.classList.toggle('open');
    renderHistory();
});
historyClose.addEventListener('click', () => historyPanel.classList.remove('open'));

function saveToHistory(result, name) {
    const history = JSON.parse(localStorage.getItem('dgl_history') || '[]');
    history.unshift({
        name, diagnosis: result.primary_diagnosis,
        risk: Math.round(result.primary_risk_score * 100),
        confidence: Math.round(result.confidence_score * 100),
        date: new Date().toLocaleString(),
        diseases: result.diseases
    });
    if (history.length > 20) history.pop();
    localStorage.setItem('dgl_history', JSON.stringify(history));
}

function renderHistory() {
    const history = JSON.parse(localStorage.getItem('dgl_history') || '[]');
    historyList.innerHTML = '';
    if (history.length === 0) {
        historyList.innerHTML = '<p class="history-empty">No previous analyses</p>';
        return;
    }
    history.forEach(h => {
        const div = document.createElement('div');
        div.className = 'history-item';
        const riskColor = h.risk > 70 ? '#ff4b2b' : h.risk > 30 ? '#ffd200' : '#00e676';
        div.innerHTML = `
            <div class="history-item-name">${h.name} <span class="history-item-risk" style="color:${riskColor}">${h.risk}%</span></div>
            <div class="history-item-diag">${h.diagnosis}</div>
            <div class="history-item-date">${h.date}</div>
        `;
        historyList.appendChild(div);
    });
}
