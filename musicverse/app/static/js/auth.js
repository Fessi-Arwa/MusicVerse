document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('[data-toggle-password]').forEach((button) => {
        button.addEventListener('click', () => {
            const input = document.getElementById(button.dataset.togglePassword);
            if (!input) return;

            const showPassword = input.type === 'password';
            input.type = showPassword ? 'text' : 'password';
            button.setAttribute('aria-pressed', String(showPassword));

            const isConfirmation = input.id === 'confirm_password';
            const action = showPassword ? 'Masquer' : 'Afficher';
            button.setAttribute(
                'aria-label',
                `${action} le mot de passe${isConfirmation ? ' de confirmation' : ''}`
            );
        });
    });
});
