// Frontend JavaScript for alumni outreach tool

// State management
let processingInterval = null;
let resultsData = null;

// DOM elements
const steps = {
    upload: document.getElementById('step-upload'),
    processing: document.getElementById('step-processing'),
    results: document.getElementById('step-results')
};

const form = document.getElementById('upload-form');
const progressFill = document.getElementById('progress-fill');
const progressText = document.getElementById('progress-text');
const progressPercent = document.getElementById('progress-percent');
const downloadBtn = document.getElementById('download-btn');
const restartBtn = document.getElementById('restart-btn');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    // Form submission
    form.addEventListener('submit', handleFormSubmit);

    // Download button
    if (downloadBtn) {
        downloadBtn.addEventListener('click', handleDownload);
    }

    // Restart button
    if (restartBtn) {
        restartBtn.addEventListener('click', handleRestart);
    }
});

// Handle form submission
async function handleFormSubmit(e) {
    e.preventDefault();

    const formData = new FormData(form);

    // Switch to processing view
    showStep('processing');

    try {
        // Start processing
        const response = await fetch('/api/process', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Processing failed');
        }

        const data = await response.json();

        if (data.success) {
            resultsData = data.results;
            displayResults(data.results, data.stats);
            showStep('results');
        } else {
            throw new Error('Processing failed');
        }

    } catch (error) {
        alert(`Error: ${error.message}`);
        showStep('upload');
    }
}

// Poll for progress updates
function startProgressPolling() {
    if (processingInterval) {
        clearInterval(processingInterval);
    }

    processingInterval = setInterval(async () => {
        try {
            const response = await fetch('/api/progress');
            const data = await response.json();

            updateProgress(data.progress, data.message);

            if (data.stage === 'complete') {
                clearInterval(processingInterval);
            } else if (data.stage === 'error') {
                clearInterval(processingInterval);
                alert(`Error: ${data.message}`);
                showStep('upload');
            }
        } catch (error) {
            console.error('Progress polling error:', error);
        }
    }, 1000);
}

// Update progress bar
function updateProgress(percent, message) {
    progressFill.style.width = `${percent}%`;
    progressPercent.textContent = `${percent}%`;
    progressText.textContent = message;
}

// Display results
function displayResults(results, stats) {
    // Update stats
    const statsContainer = document.getElementById('results-stats');
    statsContainer.innerHTML = `
        <div class="stat-card">
            <div class="stat-value">${stats.after_llm}</div>
            <div class="stat-label">Strong Matches</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">${stats.faang_count}</div>
            <div class="stat-label">FAANG Alumni</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">${stats.startup_count}</div>
            <div class="stat-label">Startup Founders</div>
        </div>
        <div class="stat-card">
            <div class="stat-value">${stats.total_loaded}</div>
            <div class="stat-label">Total Processed</div>
        </div>
    `;

    // Display preview
    const previewList = document.getElementById('preview-list');
    const alumni = results.alumni || [];

    previewList.innerHTML = alumni.slice(0, 10).map(person => `
        <div class="preview-item">
            <div class="preview-name">${person.Name || 'Unknown'}</div>
            <div class="preview-role">
                ${person['Current Position'] || 'N/A'} @ ${person['Current Company'] || 'N/A'}
            </div>
            <div class="preview-badges">
                ${person.is_faang ? '<span class="badge badge-faang">FAANG</span>' : ''}
                ${person.is_startup ? '<span class="badge badge-startup">Startup</span>' : ''}
                <span class="badge" style="background: rgba(99, 102, 241, 0.2); color: #a5b4fc;">
                    ${person.llm_confidence}% Match
                </span>
            </div>
            ${person.achievement ? `<div class="preview-achievement">"${person.achievement}"</div>` : ''}
        </div>
    `).join('');
}

// Handle download
function handleDownload() {
    if (resultsData && resultsData.filename) {
        window.location.href = `/api/download/${resultsData.filename}`;
    }
}

// Handle restart
function handleRestart() {
    form.reset();
    resultsData = null;
    showStep('upload');
}

// Show specific step
function showStep(stepName) {
    Object.keys(steps).forEach(key => {
        steps[key].classList.remove('active');
    });

    if (steps[stepName]) {
        steps[stepName].classList.add('active');

        // Start polling if we're in processing step
        if (stepName === 'processing') {
            startProgressPolling();
        }
    }
}
