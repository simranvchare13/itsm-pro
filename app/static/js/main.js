// ITSM-Pro Core Client Script

document.addEventListener('DOMContentLoaded', () => {
    // Auto dismiss flash messages after 6 seconds
    const alerts = document.querySelectorAll('[role="alert"]');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-10px)';
            setTimeout(() => alert.remove(), 500);
        }, 6000);
    });
});

// Quick fill helper for testing login credentials
function fillLogin(identifier, password) {
    const idField = document.getElementById('identifier') || document.querySelector('input[name="identifier"]');
    const passField = document.getElementById('password') || document.querySelector('input[name="password"]');
    if (idField && passField) {
        idField.value = identifier;
        passField.value = password;
        idField.classList.add('ring-2', 'ring-indigo-400');
        passField.classList.add('ring-2', 'ring-indigo-400');
        setTimeout(() => {
            idField.classList.remove('ring-2', 'ring-indigo-400');
            passField.classList.remove('ring-2', 'ring-indigo-400');
        }, 1000);
    }
}
