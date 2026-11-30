/**
 * ElectroPro Enterprise - Advanced Interactive Admin Login Experience
 * Implements:
 * 1. 60 FPS Cursor Parallax with requestAnimationFrame & lerping
 * 2. Reactive Input Focus & Electrical Circuit Glow
 * 3. Dynamic Typing Pulse without storing/exposing sensitive data
 * 4. Animated Password Visibility Toggle
 * 5. Automatic Form Shake on Django Error
 * 6. Magnetic Button Physics on Hover
 * 7. Inactivity & Idle Detection
 * 8. Mobile Touch Support & Viewport Scaling
 */

(function () {
    'use strict';

    // State Variables
    let mouseX = 0, mouseY = 0;
    let targetX = 0, targetY = 0;
    let isIdle = false;
    let idleTimer = null;
    const IDLE_TIMEOUT_MS = 4500;
    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    document.addEventListener('DOMContentLoaded', function () {
        initMouseParallax();
        initInputReactions();
        initPasswordToggle();
        initMagneticButton();
        initIdleDetection();
        initErrorShake();
        initFormSubmission();
    });

    /**
     * 1. 60 FPS Cursor Parallax with Lerping
     */
    function initMouseParallax() {
        if (prefersReducedMotion) return;

        const stage = document.getElementById('scene3DStage');
        const layers = document.querySelectorAll('[data-parallax-depth]');
        const blobs = document.querySelectorAll('.mesh-blob');

        if (!stage) return;

        // Window Mouse Movement Listener
        window.addEventListener('mousemove', function (e) {
            resetIdleState();

            const halfW = window.innerWidth / 2;
            const halfH = window.innerHeight / 2;

            // Normalized coordinates (-1 to 1)
            targetX = (e.clientX - halfW) / halfW;
            targetY = (e.clientY - halfH) / halfH;
        }, { passive: true });

        // Touch Parallax for Mobile
        window.addEventListener('touchmove', function (e) {
            resetIdleState();
            if (e.touches.length > 0) {
                const touch = e.touches[0];
                const halfW = window.innerWidth / 2;
                const halfH = window.innerHeight / 2;
                targetX = (touch.clientX - halfW) / halfW * 0.5;
                targetY = (touch.clientY - halfH) / halfH * 0.5;
            }
        }, { passive: true });

        // Animation Loop using requestAnimationFrame
        function renderLoop() {
            // Linear interpolation (lerp factor 0.08 for fluid response)
            mouseX += (targetX - mouseX) * 0.08;
            mouseY += (targetY - mouseY) * 0.08;

            if (stage && !isIdle && window.innerWidth >= 992) {
                const rotX = -mouseY * 12; // tilt degrees
                const rotY = mouseX * 16;
                stage.style.transform = `rotateX(${rotX.toFixed(2)}deg) rotateY(${rotY.toFixed(2)}deg)`;
            }

            // Move individual parallax layers according to depth
            layers.forEach(layer => {
                const depth = parseFloat(layer.getAttribute('data-parallax-depth')) || 0.1;
                const moveX = (mouseX * depth * 50).toFixed(2);
                const moveY = (mouseY * depth * 50).toFixed(2);
                layer.style.transform = `translate3d(${moveX}px, ${moveY}px, 0)`;
            });

            // Ambient background mesh displacement
            blobs.forEach((blob, idx) => {
                const factor = (idx + 1) * 15;
                const bx = (mouseX * factor).toFixed(2);
                const by = (mouseY * factor).toFixed(2);
                blob.style.transform = `translate(${bx}px, ${by}px)`;
            });

            requestAnimationFrame(renderLoop);
        }

        requestAnimationFrame(renderLoop);
    }

    /**
     * 2. Reactive Input Focus & Circuit Board Lighting
     */
    function initInputReactions() {
        const inputGroups = document.querySelectorAll('.reactive-field-group');
        const circuitNodes = document.querySelectorAll('.circuit-glow-node');

        inputGroups.forEach(group => {
            const input = group.querySelector('.reactive-input');
            const typingDot = group.querySelector('.typing-pulse-dot');

            if (!input) return;

            // Focus event
            input.addEventListener('focus', function () {
                resetIdleState();
                group.classList.add('is-focused');
                // Illuminate circuit nodes
                circuitNodes.forEach(node => {
                    node.style.filter = 'drop-shadow(0 0 14px #0066ff)';
                });
            });

            // Blur event
            input.addEventListener('blur', function () {
                group.classList.remove('is-focused');
                circuitNodes.forEach(node => {
                    node.style.filter = '';
                });
            });

            // 3. Typing Interaction (Micro-pulse without touching password values)
            input.addEventListener('input', function () {
                resetIdleState();
                if (typingDot) {
                    typingDot.classList.add('active');
                    clearTimeout(typingDot.pulseTimeout);
                    typingDot.pulseTimeout = setTimeout(() => {
                        typingDot.classList.remove('active');
                    }, 280);
                }
            });
        });
    }

    /**
     * 4. Animated Password Visibility Toggle
     */
    function initPasswordToggle() {
        const toggleBtn = document.getElementById('passwordToggleBtn');
        const passwordInput = document.getElementById('loginPassword');
        const toggleIcon = document.getElementById('passwordToggleIcon');

        if (!toggleBtn || !passwordInput || !toggleIcon) return;

        toggleBtn.addEventListener('click', function (e) {
            e.preventDefault();
            resetIdleState();

            const isPassword = passwordInput.getAttribute('type') === 'password';

            if (isPassword) {
                passwordInput.setAttribute('type', 'text');
                toggleIcon.classList.remove('bi-eye');
                toggleIcon.classList.add('bi-eye-slash');
                toggleBtn.setAttribute('title', 'Hide password');
                toggleBtn.style.color = '#ff6b6b';
            } else {
                passwordInput.setAttribute('type', 'password');
                toggleIcon.classList.remove('bi-eye-slash');
                toggleIcon.classList.add('bi-eye');
                toggleBtn.setAttribute('title', 'Show password');
                toggleBtn.style.color = '';
            }

            // Quick tactile scale bounce
            toggleBtn.style.transform = 'translateY(-50%) scale(1.2)';
            setTimeout(() => {
                toggleBtn.style.transform = 'translateY(-50%) scale(1)';
            }, 180);
        });
    }

    /**
     * 5. Form Error Shake
     */
    function initErrorShake() {
        const errorAlert = document.getElementById('loginErrorAlert');
        const formWrap = document.getElementById('loginFormContainer');

        if (errorAlert && formWrap) {
            // Trigger gentle shake animation on load
            formWrap.style.animation = 'errorShake 0.6s cubic-bezier(0.36, 0.07, 0.19, 0.97) both';
            
            // Focus username field for convenience
            const usernameInput = document.getElementById('loginUsername');
            if (usernameInput) {
                usernameInput.focus();
            }
        }
    }

    /**
     * 6. Magnetic Button Physics & Loading State
     */
    function initMagneticButton() {
        if (prefersReducedMotion) return;

        const btn = document.getElementById('magneticSubmitBtn');
        if (!btn) return;

        // Magnetic attraction within bounding box
        btn.addEventListener('mousemove', function (e) {
            resetIdleState();
            const rect = btn.getBoundingClientRect();
            const x = e.clientX - rect.left - rect.width / 2;
            const y = e.clientY - rect.top - rect.height / 2;

            btn.style.transform = `translate(${x * 0.25}px, ${y * 0.25}px)`;
        });

        btn.addEventListener('mouseleave', function () {
            btn.style.transform = 'translate(0px, 0px)';
        });
    }

    /**
     * Form Submission Loading Animation
     */
    function initFormSubmission() {
        const form = document.getElementById('adminLoginForm');
        const submitBtn = document.getElementById('magneticSubmitBtn');
        const btnText = document.getElementById('submitBtnText');

        if (!form || !submitBtn) return;

        form.addEventListener('submit', function () {
            submitBtn.classList.add('is-submitting');
            if (btnText) {
                btnText.textContent = 'Authenticating...';
            }
        });
    }

    /**
     * 7. Inactivity & Idle Detection
     */
    function initIdleDetection() {
        const stage = document.getElementById('scene3DStage');

        function enterIdle() {
            isIdle = true;
            targetX = 0;
            targetY = 0;
            if (stage) stage.classList.add('is-idle');
        }

        function wakeUp() {
            if (isIdle) {
                isIdle = false;
                if (stage) stage.classList.remove('is-idle');
            }
            clearTimeout(idleTimer);
            idleTimer = setTimeout(enterIdle, IDLE_TIMEOUT_MS);
        }

        window.resetIdleState = wakeUp;

        // Activity Listeners
        window.addEventListener('keydown', wakeUp, { passive: true });
        window.addEventListener('click', wakeUp, { passive: true });
        window.addEventListener('scroll', wakeUp, { passive: true });

        // Start timer
        idleTimer = setTimeout(enterIdle, IDLE_TIMEOUT_MS);
    }

})();
