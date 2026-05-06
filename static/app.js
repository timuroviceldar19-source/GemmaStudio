function copyToClipboard(elementId) {
    const el = document.getElementById(elementId);
    if (!el) return;
    const text = typeof el.value === 'string' ? el.value : (el.innerText || el.textContent);
    navigator.clipboard.writeText(text).then(() => {
        showToast('Copied to clipboard');
    }).catch(err => {
        console.error('Failed to copy: ', err);
        showToast('Copy failed');
    });
}

function showToast(message) {
    const toast = document.getElementById('toast');
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add('visible');
    window.clearTimeout(window.gemmaStudioToastTimer);
    window.gemmaStudioToastTimer = window.setTimeout(() => {
        toast.classList.remove('visible');
    }, 1800);
}
