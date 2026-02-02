const markersForm = document.getElementById('markers-form');
const dnaInput = document.getElementById('dna-input');
const dnaDropZone = document.getElementById('dna-drop-zone');
const dnaFilename = document.getElementById('dna-filename');
const analyzeBtn = document.getElementById('analyze-btn');

const welcomeCard = document.getElementById('welcome-card');
const resultsCard = document.getElementById('results-card');

const riskPercent = document.getElementById('risk-percent');
const riskLabel = document.getElementById('risk-label');
const confidenceVal = document.getElementById('confidence-val');
const confidenceBar = document.getElementById('confidence-bar');
const recommendationBox = document.getElementById('recommendation-box');

let shapChart = null;
let uploadedDnaData = null;
let uploadedDnaSequence = null;

// DNA Drop Zone Handlers
dnaDropZone.addEventListener('click', () => dnaInput.click());

dnaDropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dnaDropZone.style.borderColor = 'var(--primary)';
    dnaDropZone.style.background = 'rgba(0, 242, 254, 0.05)';
});

dnaDropZone.addEventListener('dragleave', () => {
    dnaDropZone.style.borderColor = 'var(--glass-border)';
    dnaDropZone.style.background = 'rgba(255, 255, 255, 0.02)';
});

dnaDropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dnaDropZone.style.borderColor = 'var(--glass-border)';
    const file = e.dataTransfer.files[0];
    handleDnaFile(file);
});

dnaInput.addEventListener('change', (e) => {
    handleDnaFile(e.target.files[0]);
});

function handleDnaFile(file) {
    if (!file) return;
    dnaFilename.textContent = `Attached: ${file.name}`;
    dnaFilename.style.color = 'var(--primary)';

    const reader = new FileReader();
    reader.onload = (e) => {
        const text = e.target.result;

        // Detect if it's a FASTA/Raw Sequence (like the RET dataset provided)
        if (text.startsWith('>') || text.length > 500) {
            uploadedDnaSequence = text;
            uploadedDnaData = null; // Clear SNP data if raw sequence is used
            console.log("Raw Genomic Dataset locked for deep analysis.");
        } else {
            // SNP parsing logic for simpler files
            uploadedDnaData = {};
            if (text.includes('rs7903146')) {
                uploadedDnaData['rs7903146'] = text.includes('rs7903146,TT') ? 'TT' : 'CT';
            }
            if (text.includes('rs12255372')) {
                uploadedDnaData['rs12255372'] = 'GT';
            }
            if (text.includes('rs5219')) {
                uploadedDnaData['rs5219'] = 'GG';
            }
            uploadedDnaSequence = null;
            console.log("Genomic markers sequence locked:", uploadedDnaData);
        }
    };
    reader.readAsText(file);
}

markersForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    analyzeBtn.disabled = true;
    analyzeBtn.innerHTML = '<span style="animation: pulse 1s infinite;">SYNTHESIZING SIGNALS...</span>';

    const payload = {
        age: parseInt(document.getElementById('age').value),
        bmi: parseFloat(document.getElementById('bmi').value),
        systolic_bp_proxy: parseFloat(document.getElementById('systolic').value),
        diastolic_bp_proxy: parseFloat(document.getElementById('diastolic').value),
        physical_activity_level: 6.5,
        sleep_quality_score: parseFloat(document.getElementById('sleep_quality_score').value),
        stress_level: parseFloat(document.getElementById('stress_level').value),
        dietary_glycemic_index_avg: 48.0,
        family_history_score: 0.5,
        hydration_index: 0.75,
        screen_time_hours: 5.5,
        dna_data: uploadedDnaData,
        raw_dna_sequence: uploadedDnaSequence
    };

    try {
        const response = await fetch('/api/v1/predict', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        if (!response.ok) throw new Error('Neural Core Offline');

        const result = await response.json();
        displayResults(result);
    } catch (err) {
        alert("Error: " + err.message);
    } finally {
        analyzeBtn.disabled = false;
        analyzeBtn.textContent = 'INITIALIZE AI DIAGNOSTIC';
    }
});

function displayResults(data) {
    welcomeCard.classList.add('hidden');
    resultsCard.classList.remove('hidden');

    // Update Scores
    const scoreVal = Math.round(data.risk_score * 100);
    riskPercent.textContent = `${scoreVal}%`;
    riskLabel.textContent = data.risk_level + " Risk";

    // Color Logic for Risk
    const riskColor = scoreVal > 70 ? '#ff4b2b' : (scoreVal > 30 ? '#ffd200' : '#00f2fe');
    riskPercent.style.background = `linear-gradient(to bottom, #fff, ${riskColor})`;
    riskPercent.style.webkitBackgroundClip = 'text';
    riskLabel.style.color = riskColor;

    // Confidence Bar
    confidenceVal.textContent = `${Math.round(data.confidence_score * 100)}%`;
    setTimeout(() => {
        confidenceBar.style.width = `${data.confidence_score * 100}%`;
    }, 100);

    // Recommendation
    recommendationBox.textContent = data.recommendation;

    // SHAP Chart Refinement
    const labels = data.top_features.map(f => f.feature_name.replace(/_/g, ' ').toUpperCase());
    const impacts = data.top_features.map(f => f.impact);

    if (shapChart) shapChart.destroy();

    const ctx = document.getElementById('shap-chart').getContext('2d');
    shapChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                data: impacts,
                backgroundColor: impacts.map(v => v > 0 ? 'rgba(255, 75, 43, 0.4)' : 'rgba(0, 242, 254, 0.4)'),
                borderColor: impacts.map(v => v > 0 ? '#ff4b2b' : '#00f2fe'),
                borderWidth: 2,
                borderRadius: 8,
                borderSkipped: false,
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            layout: { padding: { left: 0, right: 20 } },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: 'rgba(0,0,0,0.8)',
                    titleFont: { family: 'Outfit', size: 14 },
                    bodyFont: { family: 'Inter', size: 12 }
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255,255,255,0.05)', drawBorder: false },
                    ticks: { color: 'rgba(255,255,255,0.5)', font: { family: 'Inter', size: 10 } }
                },
                y: {
                    grid: { display: false },
                    ticks: { color: '#fff', font: { family: 'Outfit', weight: '600', size: 11 } }
                }
            },
            animation: {
                duration: 2000,
                easing: 'easeOutQuart'
            }
        }
    });
}
