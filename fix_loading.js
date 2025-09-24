// Emergency fix for stuck loading states
// Paste this in browser console if buttons get stuck

// Clear all loading states
document.querySelectorAll('.btn').forEach(btn => {
    btn.disabled = false;
    const spinner = btn.querySelector('.spinner');
    if (spinner) spinner.remove();
});

// Reset loading flag if UI object exists
if (typeof ui !== 'undefined') {
    ui.loading = false;
    ui.showStatus('Loading states manually cleared', 'success');
}

console.log('🔧 Emergency loading state fix applied');
console.log('💡 In the future, use Escape key or Ctrl+R to clear loading states');