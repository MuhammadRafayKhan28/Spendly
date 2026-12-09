// Set category bar widths from data-percent (keeps style attributes out of the template).
document.querySelectorAll('[data-percent]').forEach(function (bar) {
    var percent = Number(bar.dataset.percent);
    if (!isNaN(percent)) {
        bar.style.width = Math.max(0, Math.min(100, percent)) + '%';
    }
});
