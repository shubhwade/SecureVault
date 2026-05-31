/* ═══════════════════════════════════════════════════════════
   SecureVault — Frontend Application Logic
   Handles API calls, toasts, loading states, and utilities.
   ═══════════════════════════════════════════════════════════ */

// ── API Helper ──────────────────────────────────────────────
async function apiPost(url, body) {
    return fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify(body),
    });
}


// ── Toast Notifications ─────────────────────────────────────
function showToast(title, message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const icons = {
        success: '✓',
        error: '✕',
        warning: '⚠',
        info: 'ℹ',
    };

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
        <span class="toast-icon">${icons[type] || icons.info}</span>
        <div class="toast-content">
            <div class="toast-title">${title}</div>
            <div class="toast-message">${message}</div>
        </div>
        <button class="toast-close" onclick="dismissToast(this.parentElement)">✕</button>
    `;

    container.appendChild(toast);

    // Auto-dismiss after 5 seconds
    setTimeout(() => dismissToast(toast), 5000);
}

function dismissToast(toast) {
    if (!toast || !toast.parentElement) return;
    toast.classList.add('removing');
    setTimeout(() => {
        if (toast.parentElement) {
            toast.parentElement.removeChild(toast);
        }
    }, 250);
}


// ── Alert Banners ───────────────────────────────────────────
function showAlert(container, message, type = 'error') {
    if (!container) return;

    const icons = {
        error: '✕',
        success: '✓',
        info: 'ℹ',
    };

    container.innerHTML = `
        <div class="alert alert-${type}">
            <span>${icons[type] || ''}</span>
            <span>${message}</span>
        </div>
    `;

    // Auto-clear after 8 seconds
    setTimeout(() => {
        if (container) container.innerHTML = '';
    }, 8000);
}


// ── Loading State ───────────────────────────────────────────
function setLoading(button, textEl, isLoading, text) {
    if (isLoading) {
        button.disabled = true;
        textEl.innerHTML = `<span class="spinner"></span> ${text}`;
    } else {
        button.disabled = false;
        textEl.textContent = text;
    }
}


// ── Password Toggle ─────────────────────────────────────────
function togglePassword(inputId, btn) {
    const input = document.getElementById(inputId);
    if (input.type === 'password') {
        input.type = 'text';
        btn.textContent = '🙈';
    } else {
        input.type = 'password';
        btn.textContent = '👁️';
    }
}


// ── Password Strength ───────────────────────────────────────
function updatePasswordStrength(password) {
    const bar = document.getElementById('strength-bar');
    const label = document.getElementById('strength-label');
    if (!bar || !label) return;

    let score = 0;
    if (password.length >= 8) score++;
    if (/[A-Z]/.test(password)) score++;
    if (/[a-z]/.test(password)) score++;
    if (/\d/.test(password)) score++;
    if (/[!@#$%^&*(),.?":{}|<>]/.test(password)) score++;

    const levels = [
        { cls: '', text: '' },
        { cls: 'weak', text: 'Weak' },
        { cls: 'fair', text: 'Fair' },
        { cls: 'good', text: 'Good' },
        { cls: 'strong', text: 'Strong' },
        { cls: 'strong', text: 'Very Strong' },
    ];

    const level = levels[score] || levels[0];
    bar.className = `strength-bar-fill ${level.cls}`;
    label.textContent = level.text;
}
