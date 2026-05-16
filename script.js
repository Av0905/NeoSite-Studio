const menuToggle = document.getElementById('menuToggle');
const siteNav = document.getElementById('siteNav');
const yearNode = document.getElementById('year');
const demoForm = document.getElementById('demoForm');
const formStatus = document.getElementById('formStatus');

if (menuToggle && siteNav) {
    menuToggle.addEventListener('click', () => {
        const expanded = menuToggle.getAttribute('aria-expanded') === 'true';
        menuToggle.setAttribute('aria-expanded', String(!expanded));
        siteNav.classList.toggle('open');
    });
}

if (yearNode) yearNode.textContent = String(new Date().getFullYear());

if (demoForm) {
    demoForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const formData = new FormData(demoForm);
        const payload = Object.fromEntries(formData.entries());

        formStatus.textContent = 'Submitting...';

        try {
            const response = await fetch('/api/demo', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });
            const result = await response.json();

            if (!response.ok || !result.ok) {
                throw new Error(result.message || 'Submission failed');
            }

            formStatus.textContent = `Success! ${result.message} ${result.emailStatus}`;
            demoForm.reset();
        } catch (error) {
            formStatus.textContent = `Error: ${error.message}`;
        }
    });
}
