/* ────────────────────────────────────────────────────────
   AI Skin Analyzer — Frontend Logic
────────────────────────────────────────────────────────── */

'use strict';

// ── DOM refs ──────────────────────────────────────────────
const dropZone       = document.getElementById('drop-zone');
const fileInput      = document.getElementById('file-input');
const dropPrompt     = document.getElementById('drop-zone-prompt');
const previewWrapper = document.getElementById('preview-wrapper');
const previewImg     = document.getElementById('preview-img');
const removeBtn      = document.getElementById('remove-btn');
const analyzeBtn     = document.getElementById('analyze-btn');
const btnText        = document.getElementById('btn-text');
const btnSpinner     = document.getElementById('btn-spinner');
const errorBanner    = document.getElementById('error-banner');
const loadingOverlay = document.getElementById('loading-overlay');
const loadingStep    = document.getElementById('loading-step');
const uploadSection  = document.getElementById('upload-section');
const resultsSection = document.getElementById('results-section');
const newAnalysisBtn = document.getElementById('new-analysis-btn');

let selectedFile = null;

// ── Drag & Drop ───────────────────────────────────────────
['dragenter', 'dragover'].forEach(evt =>
  dropZone.addEventListener(evt, e => { e.preventDefault(); dropZone.classList.add('drag-over'); })
);
['dragleave', 'drop'].forEach(evt =>
  dropZone.addEventListener(evt, e => { e.preventDefault(); dropZone.classList.remove('drag-over'); })
);
dropZone.addEventListener('drop', e => {
  const file = e.dataTransfer.files[0];
  if (file) handleFile(file);
});

// ── Click to open file picker ─────────────────────────────
dropZone.addEventListener('click', e => {
  if (e.target === removeBtn || removeBtn.contains(e.target)) return;
  fileInput.click();
});
dropZone.addEventListener('keydown', e => {
  if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileInput.click(); }
});
fileInput.addEventListener('change', () => {
  if (fileInput.files[0]) handleFile(fileInput.files[0]);
});

// ── Remove selected image ─────────────────────────────────
removeBtn.addEventListener('click', e => {
  e.stopPropagation();
  clearFile();
});

// ── Handle selected file ──────────────────────────────────
function handleFile(file) {
  const allowed = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp'];
  if (!allowed.includes(file.type)) {
    showError('Unsupported file type. Please upload a JPEG, PNG, or WebP image.');
    return;
  }
  if (file.size > 10 * 1024 * 1024) {
    showError('File is too large. Maximum allowed size is 10 MB.');
    return;
  }
  hideError();
  selectedFile = file;

  const reader = new FileReader();
  reader.onload = e => {
    previewImg.src = e.target.result;
    dropPrompt.classList.add('hidden');
    previewWrapper.classList.remove('hidden');
    analyzeBtn.disabled = false;
  };
  reader.readAsDataURL(file);
}

function clearFile() {
  selectedFile = null;
  previewImg.src = '';
  fileInput.value = '';
  previewWrapper.classList.add('hidden');
  dropPrompt.classList.remove('hidden');
  analyzeBtn.disabled = true;
  hideError();
}

// ── Analyze ───────────────────────────────────────────────
analyzeBtn.addEventListener('click', runAnalysis);

async function runAnalysis() {
  if (!selectedFile) return;

  setAnalyzing(true);
  hideError();

  const steps = [
    'Scanning image…',
    'Detecting skin features…',
    'Evaluating hydration and texture…',
    'Checking pores and pigmentation…',
    'Generating your skincare report…',
  ];
  let stepIdx = 0;
  loadingStep.textContent = steps[0];
  const stepTimer = setInterval(() => {
    stepIdx = (stepIdx + 1) % steps.length;
    loadingStep.textContent = steps[stepIdx];
  }, 1800);

  loadingOverlay.classList.remove('hidden');

  try {
    const formData = new FormData();
    formData.append('file', selectedFile);

    const response = await fetch('/analyze', { method: 'POST', body: formData });
    clearInterval(stepTimer);

    if (!response.ok) {
      const err = await response.json().catch(() => ({ detail: 'Unknown error.' }));
      throw new Error(err.detail || `Server error ${response.status}`);
    }

    const json = await response.json();
    if (!json.success || !json.data) throw new Error('Invalid response from server.');

    loadingOverlay.classList.add('hidden');
    setAnalyzing(false);
    renderReport(json.data);

  } catch (err) {
    clearInterval(stepTimer);
    loadingOverlay.classList.add('hidden');
    setAnalyzing(false);
    showError(err.message || 'Something went wrong. Please try again.');
  }
}

function setAnalyzing(active) {
  analyzeBtn.disabled = active;
  btnText.textContent  = active ? 'Analyzing…' : 'Analyze My Skin';
  btnSpinner.classList.toggle('hidden', !active);
}

// ── New Analysis ──────────────────────────────────────────
newAnalysisBtn.addEventListener('click', () => {
  resultsSection.classList.add('hidden');
  uploadSection.classList.remove('hidden');
  clearFile();
  window.scrollTo({ top: 0, behavior: 'smooth' });
});

// ── Error helpers ─────────────────────────────────────────
function showError(msg) {
  errorBanner.textContent = msg;
  errorBanner.classList.remove('hidden');
}
function hideError() {
  errorBanner.classList.add('hidden');
  errorBanner.textContent = '';
}

// ── Render Report ─────────────────────────────────────────
function renderReport(data) {
  // 1. Overview
  document.getElementById('skin-overview-text').textContent = data.skin_overview;

  // 2. Health Score
  renderScore(data.skin_health_score);

  // 3. Skin Metrics
  renderMetrics(data.skin_metrics);

  // 4. Positives & Improvements
  renderList('positives-list',    data.positives);
  renderList('improvements-list', data.improvements);

  // 5. Routines
  renderRoutine('morning-routine-list', data.morning_routine);
  renderRoutine('night-routine-list',   data.night_routine);

  // 6. Products
  renderProducts(data.recommended_products);

  // 7. Tips
  renderTips(data.healthy_skin_tips);

  // 8. Derm note & disclaimer
  document.getElementById('derm-note-text').textContent    = data.dermatologist_note;
  document.getElementById('disclaimer-text').textContent   = data.disclaimer;

  // Show results, hide upload
  uploadSection.classList.add('hidden');
  resultsSection.classList.remove('hidden');
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ── Score ─────────────────────────────────────────────────
function renderScore(scoreData) {
  const score    = Math.max(0, Math.min(100, scoreData.score));
  const numEl    = document.getElementById('score-number');
  const ringFill = document.getElementById('score-ring-fill');
  const explEl   = document.getElementById('score-explanation');

  explEl.textContent = scoreData.explanation;

  // Colour thresholds
  let colour;
  if (score >= 70) colour = 'var(--clr-score-high)';
  else if (score >= 45) colour = 'var(--clr-score-mid)';
  else colour = 'var(--clr-score-low)';
  ringFill.style.stroke = colour;
  numEl.style.color     = colour;

  // Animate counter
  const duration = 1200;
  const start    = performance.now();
  function tick(now) {
    const pct  = Math.min((now - start) / duration, 1);
    const ease = 1 - Math.pow(1 - pct, 3);
    numEl.textContent = Math.round(ease * score);
    // Animate ring: circumference = 2π × 50 ≈ 314.16
    const offset = 314.16 * (1 - ease * score / 100);
    ringFill.style.strokeDashoffset = offset;
    if (pct < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

// ── Metrics ───────────────────────────────────────────────
const METRIC_LABELS = {
  skin_type:        'Skin Type',
  hydration:        'Hydration',
  pore_visibility:  'Pores',
  fine_lines:       'Fine Lines',
  redness:          'Redness',
  skin_tone:        'Skin Tone',
};

const SEV_CLASS = {
  none:        'sev-none',
  excellent:   'sev-good',
  good:        'sev-good',
  even:        'sev-good',
  minimal:     'sev-good',
  normal:      'sev-good',
  low:         'sev-low',
  moderate:    'sev-moderate',
  'early signs': 'sev-mild',
  mild:        'sev-mild',
  'slightly uneven': 'sev-mild',
  enlarged:    'sev-moderate',
  significant: 'sev-significant',
  severe:      'sev-severe',
  uneven:      'sev-significant',
  'very enlarged': 'sev-severe',
  'very uneven':   'sev-severe',
};

function sevClass(val) {
  return SEV_CLASS[val?.toLowerCase()] || '';
}

function renderMetrics(metrics) {
  const grid = document.getElementById('metrics-grid');
  grid.innerHTML = '';

  // Simple flat metrics
  Object.entries(METRIC_LABELS).forEach(([key, label]) => {
    const val = metrics[key] || '—';
    grid.insertAdjacentHTML('beforeend', `
      <div class="metric-item">
        <div class="metric-label">${label}</div>
        <div class="metric-value ${sevClass(val)}">${capitalize(val)}</div>
      </div>
    `);
  });

  // Acne
  const acne = metrics.acne;
  if (acne) {
    const display = acne.severity === 'none'
      ? 'None'
      : `${capitalize(acne.severity)}${acne.locations?.length ? ' · ' + acne.locations.slice(0,2).join(', ') : ''}`;
    grid.insertAdjacentHTML('beforeend', `
      <div class="metric-item">
        <div class="metric-label">Acne</div>
        <div class="metric-value ${sevClass(acne.severity)}">${display}</div>
      </div>
    `);
  }

  // Pigmentation
  const pig = metrics.pigmentation;
  if (pig) {
    grid.insertAdjacentHTML('beforeend', `
      <div class="metric-item">
        <div class="metric-label">Pigmentation</div>
        <div class="metric-value ${pig.present ? sevClass(pig.severity) : 'sev-good'}">
          ${pig.present ? capitalize(pig.severity) : 'None detected'}
        </div>
      </div>
    `);
  }

  // Under-eye
  const ue = metrics.under_eye;
  if (ue) {
    grid.insertAdjacentHTML('beforeend', `
      <div class="metric-item">
        <div class="metric-label">Dark Circles</div>
        <div class="metric-value ${sevClass(ue.dark_circles)}">${capitalize(ue.dark_circles)}</div>
      </div>
      <div class="metric-item">
        <div class="metric-label">Puffiness</div>
        <div class="metric-value ${sevClass(ue.puffiness)}">${capitalize(ue.puffiness)}</div>
      </div>
    `);
  }
}

// ── Simple list ───────────────────────────────────────────
function renderList(id, items) {
  const el = document.getElementById(id);
  el.innerHTML = (items || []).map(item => `<li>${escHtml(item)}</li>`).join('');
}

// ── Routine ───────────────────────────────────────────────
function renderRoutine(id, steps) {
  const el = document.getElementById(id);
  el.innerHTML = (steps || []).map((s, i) => `
    <li class="routine-step-item">
      <div class="step-number">${i + 1}</div>
      <div class="step-body">
        <div class="step-name">${escHtml(s.step)}</div>
        <div class="step-rec">${escHtml(s.recommendation)}</div>
        <div class="step-reason">${escHtml(s.reason)}</div>
      </div>
    </li>
  `).join('');
}

// ── Products ──────────────────────────────────────────────
function renderProducts(products) {
  const grid = document.getElementById('products-grid');
  grid.innerHTML = (products || []).map(p => `
    <div class="product-card">
      <div class="product-category">${escHtml(p.category)}</div>

      <div class="product-section-label">Key Ingredients</div>
      <div class="product-tags">
        ${(p.key_ingredients || []).map(i => `<span class="tag">${escHtml(i)}</span>`).join('')}
      </div>

      ${p.suggested_brands?.length ? `
        <div class="product-section-label">Suggestions</div>
        <div class="product-tags">
          ${p.suggested_brands.map(b => `<span class="tag tag-brand">${escHtml(b)}</span>`).join('')}
        </div>
      ` : ''}

      ${p.notes ? `<div class="product-notes">${escHtml(p.notes)}</div>` : ''}
    </div>
  `).join('');
}

// ── Tips ──────────────────────────────────────────────────
function renderTips(tips) {
  const el = document.getElementById('tips-list');
  el.innerHTML = (tips || []).map(t => `<li>${escHtml(t)}</li>`).join('');
}

// ── Helpers ───────────────────────────────────────────────
function capitalize(str) {
  if (!str) return '';
  return str.charAt(0).toUpperCase() + str.slice(1);
}

function escHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
