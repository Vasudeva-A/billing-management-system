/**
 * ElectroPro - Core Frontend Scripts
 * Live Asia/Kolkata Clock, Dynamic Greetings, UI Enhancements & Toast Handling
 */

document.addEventListener('DOMContentLoaded', function () {
    // 1. Initialize Asia/Kolkata Live Clock & Greeting
    initLiveClockAndGreeting();

    // 2. Initialize Password Show/Hide Toggles
    initPasswordToggles();

    // 3. Initialize Bootstrap Toasts and Auto-Dismiss Alerts
    initAlertsAndToasts();

    // 4. Mobile Sidebar Navigation Toggle
    initSidebarToggle();
});

/**
 * Live Clock and Dynamic Greeting based on Asia/Kolkata Timezone
 */
function initLiveClockAndGreeting() {
    const clockEl = document.getElementById('liveClockTime');
    const dateEl = document.getElementById('liveClockDate');
    const greetingEl = document.getElementById('dynamicGreeting');

    function updateTime() {
        try {
            // Get current time formatted in Asia/Kolkata
            const now = new Date();
            const kolkataTimeString = now.toLocaleString("en-US", { timeZone: "Asia/Kolkata" });
            const kolkataDate = new Date(kolkataTimeString);

            const hours = kolkataDate.getHours();
            const minutes = kolkataDate.getMinutes();
            const seconds = kolkataDate.getSeconds();
            const ampm = hours >= 12 ? 'PM' : 'AM';

            const formattedHours = hours % 12 || 12;
            const pad = (n) => n.toString().padStart(2, '0');

            const timeDisplay = `${pad(formattedHours)}:${pad(minutes)}:${pad(seconds)} ${ampm} IST`;

            if (clockEl) {
                clockEl.textContent = timeDisplay;
            }

            if (dateEl) {
                const options = { weekday: 'short', year: 'numeric', month: 'short', day: 'numeric', timeZone: "Asia/Kolkata" };
                dateEl.textContent = kolkataDate.toLocaleDateString("en-IN", options);
            }

            if (greetingEl) {
                let greeting = "Welcome";
                if (hours >= 4 && hours < 12) {
                    greeting = "Good Morning";
                } else if (hours >= 12 && hours < 17) {
                    greeting = "Good Afternoon";
                } else if (hours >= 17 && hours < 22) {
                    greeting = "Good Evening";
                } else {
                    greeting = "Working Late? Welcome";
                }
                greetingEl.textContent = greeting;
            }
        } catch (e) {
            console.error("Clock update error:", e);
        }
    }

    updateTime();
    setInterval(updateTime, 1000);
}

/**
 * Password Visibility Toggle
 */
function initPasswordToggles() {
    const toggles = document.querySelectorAll('.toggle-password-btn');
    toggles.forEach(btn => {
        btn.addEventListener('click', function () {
            const targetId = this.getAttribute('data-target');
            const targetInput = document.getElementById(targetId);
            const icon = this.querySelector('i');

            if (targetInput) {
                if (targetInput.type === 'password') {
                    targetInput.type = 'text';
                    if (icon) {
                        icon.classList.remove('bi-eye');
                        icon.classList.add('bi-eye-slash');
                    }
                } else {
                    targetInput.type = 'password';
                    if (icon) {
                        icon.classList.remove('bi-eye-slash');
                        icon.classList.add('bi-eye');
                    }
                }
            }
        });
    });
}

/**
 * Bootstrap Toasts & Flash Message Handlers
 */
function initAlertsAndToasts() {
    const toastElements = document.querySelectorAll('.toast');
    toastElements.forEach(el => {
        const toast = new bootstrap.Toast(el, { autohide: true, delay: 5000 });
        toast.show();
    });

    // Auto-fade standard alerts after 6 seconds
    const autoAlerts = document.querySelectorAll('.alert-dismissible');
    autoAlerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
            if (bsAlert) bsAlert.close();
        }, 6000);
    });
}

/**
 * Mobile Sidebar Drawer
 */
function initSidebarToggle() {
    const toggleBtn = document.getElementById('sidebarToggleBtn');
    const sidebar = document.querySelector('.app-sidebar');
    const backdrop = document.getElementById('sidebarBackdrop');

    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', function () {
            sidebar.classList.toggle('show');
            if (backdrop) backdrop.classList.toggle('show');
        });
    }

    if (backdrop) {
        backdrop.addEventListener('click', function () {
            sidebar.classList.remove('show');
            backdrop.classList.remove('show');
        });
    }
}
