// Main JavaScript file for Inversiones Omega

// Global variables
const InversionesOmega = {
    init: function() {
        this.initSidebar();
        this.initAlerts();
        this.initTooltips();
        this.initConfirmations();
        this.initAjaxSetup();
    },

initSidebar: function() {
    // Set active nav link based on current URL
    const currentPath = window.location.pathname;
    const navLinks = document.querySelectorAll('.sidebar .nav-link');
    
    navLinks.forEach(link => {
        if (link.getAttribute('href') === currentPath) {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });

    // Sidebar toggle functionality
    const sidebarCollapse = document.getElementById('sidebarCollapse');
    const sidebar = document.getElementById('sidebar');
    
    if (sidebarCollapse && sidebar) {
        sidebarCollapse.addEventListener('click', function() {
            sidebar.classList.toggle('active');
        });
    }
},

    // Initialize alert auto-dismiss
    initAlerts: function() {
        const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
        alerts.forEach(alert => {
            setTimeout(() => {
                const bsAlert = new bootstrap.Alert(alert);
                bsAlert.close();
            }, 5000);
        });
    },

    // Initialize tooltips
    initTooltips: function() {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    },

    // Initialize confirmation dialogs
    initConfirmations: function() {
        const confirmButtons = document.querySelectorAll('[data-confirm]');
        confirmButtons.forEach(button => {
            button.addEventListener('click', function(e) {
                const message = this.getAttribute('data-confirm');
                if (!confirm(message)) {
                    e.preventDefault();
                    return false;
                }
            });
        });
    },

    // Setup AJAX with CSRF token
    initAjaxSetup: function() {
        // Get CSRF token
        const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]');
        if (csrfToken) {
            // Set default headers for fetch requests
            window.csrfToken = csrfToken.value;
        }
    },

    // Utility functions
    utils: {
        // Show loading spinner
        showLoading: function(element) {
            const originalContent = element.innerHTML;
            element.innerHTML = '<span class="spinner"></span> Cargando...';
            element.disabled = true;
            return originalContent;
        },

        // Hide loading spinner
        hideLoading: function(element, originalContent) {
            element.innerHTML = originalContent;
            element.disabled = false;
        },

        // Format currency
        formatCurrency: function(amount) {
            return new Intl.NumberFormat('es-CO', {
                style: 'currency',
                currency: 'COP'
            }).format(amount);
        },

        // Format date
        formatDate: function(date) {
            return new Intl.DateTimeFormat('es-CO').format(new Date(date));
        },

        // Show toast notification
        showToast: function(message, type = 'info') {
            const toastContainer = document.getElementById('toastContainer') || this.createToastContainer();
            const toast = this.createToast(message, type);
            toastContainer.appendChild(toast);
            
            const bsToast = new bootstrap.Toast(toast);
            bsToast.show();
            
            // Remove toast after it's hidden
            toast.addEventListener('hidden.bs.toast', function() {
                toast.remove();
            });
        },

        // Create toast container if it doesn't exist
        createToastContainer: function() {
            const container = document.createElement('div');
            container.id = 'toastContainer';
            container.className = 'toast-container position-fixed top-0 end-0 p-3';
            container.style.zIndex = '1055';
            document.body.appendChild(container);
            return container;
        },

        // Create toast element
        createToast: function(message, type) {
            const toast = document.createElement('div');
            toast.className = 'toast';
            toast.setAttribute('role', 'alert');
            
            const iconMap = {
                success: 'fas fa-check-circle text-success',
                error: 'fas fa-exclamation-circle text-danger',
                warning: 'fas fa-exclamation-triangle text-warning',
                info: 'fas fa-info-circle text-info'
            };
            
            toast.innerHTML = `
                <div class="toast-header">
                    <i class="${iconMap[type] || iconMap.info} me-2"></i>
                    <strong class="me-auto">Inversiones Omega</strong>
                    <button type="button" class="btn-close" data-bs-dismiss="toast"></button>
                </div>
                <div class="toast-body">
                    ${message}
                </div>
            `;
            
            return toast;
        }
    }
};

// User management functions
const UserManagement = {
    // Toggle user active status
    toggleUsuario: function(userId) {
        if (!confirm('¿Estás seguro de cambiar el estado de este usuario?')) {
            return;
        }

        const button = event.target.closest('button');
        const originalContent = InversionesOmega.utils.showLoading(button);

        fetch(`/usuarios/toggle-activo/${userId}/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': window.csrfToken,
                'Content-Type': 'application/json',
            },
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                InversionesOmega.utils.showToast(data.message, 'success');
                setTimeout(() => location.reload(), 1000);
            } else {
                InversionesOmega.utils.showToast(data.message || 'Error al cambiar el estado del usuario', 'error');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            InversionesOmega.utils.showToast('Error de conexión', 'error');
        })
        .finally(() => {
            InversionesOmega.utils.hideLoading(button, originalContent);
        });
    },

    // Reset user password
    resetPassword: function(userId) {
        if (!confirm('¿Estás seguro de restablecer la contraseña de este usuario? Se generará una nueva contraseña temporal.')) {
            return;
        }

        InversionesOmega.utils.showToast('Funcionalidad en desarrollo', 'info');
    },

    // Delete user
    deleteUsuario: function(userId) {
        if (!confirm('¿Estás seguro de eliminar este usuario? Esta acción no se puede deshacer.')) {
            return;
        }

        InversionesOmega.utils.showToast('Funcionalidad en desarrollo', 'warning');
    }
};

// Form validation
const FormValidation = {
    // Validate login form
    validateLogin: function(form) {
        const username = form.querySelector('[name="username"]').value.trim();
        const password = form.querySelector('[name="password"]').value;

        if (!username) {
            InversionesOmega.utils.showToast('El nombre de usuario es requerido', 'warning');
            return false;
        }

        if (!password) {
            InversionesOmega.utils.showToast('La contraseña es requerida', 'warning');
            return false;
        }

        return true;
    },

    // Validate user creation form
    validateUserForm: function(form) {
        let isValid = true;
        
        // Clear previous validation states
        form.querySelectorAll('.is-invalid').forEach(field => {
            field.classList.remove('is-invalid');
        });

        // Required fields validation
        const requiredFields = [
            { name: 'username', label: 'Nombre de usuario' },
            { name: 'email', label: 'Email' },
            { name: 'password1', label: 'Contraseña' },
            { name: 'password2', label: 'Confirmación de contraseña' }
        ];

        requiredFields.forEach(fieldInfo => {
            const field = form.querySelector(`[name="${fieldInfo.name}"]`);
            if (field && !field.value.trim()) {
                field.classList.add('is-invalid');
                InversionesOmega.utils.showToast(`${fieldInfo.label} es requerido`, 'warning');
                isValid = false;
            }
        });

        // Username validation
        const usernameField = form.querySelector('[name="username"]');
        if (usernameField && usernameField.value.trim()) {
            const username = usernameField.value.trim();
            
            if (username.length < 3) {
                usernameField.classList.add('is-invalid');
                InversionesOmega.utils.showToast('El nombre de usuario debe tener al menos 3 caracteres', 'warning');
                isValid = false;
            }
            
            if (username.includes(' ')) {
                usernameField.classList.add('is-invalid');
                InversionesOmega.utils.showToast('El nombre de usuario no puede contener espacios', 'warning');
                isValid = false;
            }
            
            if (!/^[\w.@+-]+$/.test(username)) {
                usernameField.classList.add('is-invalid');
                InversionesOmega.utils.showToast('El nombre de usuario contiene caracteres no válidos', 'warning');
                isValid = false;
            }
        }

        // Email validation
        const emailField = form.querySelector('[name="email"]');
        if (emailField && emailField.value.trim()) {
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!emailRegex.test(emailField.value.trim())) {
                emailField.classList.add('is-invalid');
                InversionesOmega.utils.showToast('Formato de email inválido', 'warning');
                isValid = false;
            }
        }

        // Phone validation (if provided)
        const phoneField = form.querySelector('[name="telefono"]');
        if (phoneField && phoneField.value.trim()) {
            const phoneRegex = /^\+?[\d\s\-$$$$]{7,15}$/;
            if (!phoneRegex.test(phoneField.value.trim())) {
                phoneField.classList.add('is-invalid');
                InversionesOmega.utils.showToast('Formato de teléfono inválido', 'warning');
                isValid = false;
            }
        }

        // Password validation
        const password1 = form.querySelector('[name="password1"]');
        const password2 = form.querySelector('[name="password2"]');
        
        if (password1 && password2) {
            if (password1.value !== password2.value) {
                password2.classList.add('is-invalid');
                InversionesOmega.utils.showToast('Las contraseñas no coinciden', 'warning');
                isValid = false;
            }
            
            if (password1.value.length < 8) {
                password1.classList.add('is-invalid');
                InversionesOmega.utils.showToast('La contraseña debe tener al menos 8 caracteres', 'warning');
                isValid = false;
            }
        }

        if (!isValid) {
            InversionesOmega.utils.showToast('Por favor corrige los errores en el formulario', 'error');
        }

        return isValid;
    },

    // Validate user edit form
    validateUserEditForm: function(form) {
        let isValid = true;
        
        // Clear previous validation states
        form.querySelectorAll('.is-invalid').forEach(field => {
            field.classList.remove('is-invalid');
        });

        // Required fields validation
        const requiredFields = [
            { name: 'username', label: 'Nombre de usuario' },
            { name: 'email', label: 'Email' }
        ];

        requiredFields.forEach(fieldInfo => {
            const field = form.querySelector(`[name="${fieldInfo.name}"]`);
            if (field && !field.value.trim()) {
                field.classList.add('is-invalid');
                InversionesOmega.utils.showToast(`${fieldInfo.label} es requerido`, 'warning');
                isValid = false;
            }
        });

        // Username validation
        const usernameField = form.querySelector('[name="username"]');
        if (usernameField && usernameField.value.trim()) {
            const username = usernameField.value.trim();
            
            if (username.length < 3) {
                usernameField.classList.add('is-invalid');
                InversionesOmega.utils.showToast('El nombre de usuario debe tener al menos 3 caracteres', 'warning');
                isValid = false;
            }
            
            if (username.includes(' ')) {
                usernameField.classList.add('is-invalid');
                InversionesOmega.utils.showToast('El nombre de usuario no puede contener espacios', 'warning');
                isValid = false;
            }
        }

        // Email validation
        const emailField = form.querySelector('[name="email"]');
        if (emailField && emailField.value.trim()) {
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!emailRegex.test(emailField.value.trim())) {
                emailField.classList.add('is-invalid');
                InversionesOmega.utils.showToast('Formato de email inválido', 'warning');
                isValid = false;
            }
        }

        // Phone validation (if provided)
        const phoneField = form.querySelector('[name="telefono"]');
        if (phoneField && phoneField.value.trim()) {
            const phoneRegex = /^\+?[\d\s\-$$$$]{7,15}$/;
            if (!phoneRegex.test(phoneField.value.trim())) {
                phoneField.classList.add('is-invalid');
                InversionesOmega.utils.showToast('Formato de teléfono inválido', 'warning');
                isValid = false;
            }
        }

        if (!isValid) {
            InversionesOmega.utils.showToast('Por favor corrige los errores en el formulario', 'error');
        }

        return isValid;
    },

    // Validate transaction form
    validateTransactionForm: function(form) {
        let isValid = true;
        
        // Clear previous validation states
        form.querySelectorAll('.is-invalid').forEach(field => {
            field.classList.remove('is-invalid');
        });

        // Required fields validation
        const requiredFields = [
            { name: 'tipo', label: 'Tipo de transacción' },
            { name: 'categoria', label: 'Categoría' },
            { name: 'monto', label: 'Monto' },
            { name: 'descripcion', label: 'Descripción' },
            { name: 'fecha_transaccion', label: 'Fecha de transacción' }
        ];

        requiredFields.forEach(fieldInfo => {
            const field = form.querySelector(`[name="${fieldInfo.name}"]`);
            if (field && !field.value.trim()) {
                field.classList.add('is-invalid');
                InversionesOmega.utils.showToast(`${fieldInfo.label} es requerido`, 'warning');
                isValid = false;
            }
        });

        // Amount validation
        const montoField = form.querySelector('[name="monto"]');
        if (montoField && montoField.value) {
            const monto = parseFloat(montoField.value);
            if (isNaN(monto) || monto <= 0) {
                montoField.classList.add('is-invalid');
                InversionesOmega.utils.showToast('El monto debe ser un número mayor a cero', 'warning');
                isValid = false;
            }
        }

        // Date validation
        const fechaField = form.querySelector('[name="fecha_transaccion"]');
        if (fechaField && fechaField.value) {
            const fechaTransaccion = new Date(fechaField.value);
            const hoy = new Date();
            hoy.setHours(0, 0, 0, 0);
            
            if (fechaTransaccion > hoy) {
                fechaField.classList.add('is-invalid');
                InversionesOmega.utils.showToast('La fecha de transacción no puede ser futura', 'warning');
                isValid = false;
            }
        }

        // Description validation
        const descripcionField = form.querySelector('[name="descripcion"]');
        if (descripcionField && descripcionField.value.trim()) {
            if (descripcionField.value.trim().length < 10) {
                descripcionField.classList.add('is-invalid');
                InversionesOmega.utils.showToast('La descripción debe tener al menos 10 caracteres', 'warning');
                isValid = false;
            }
        }

        if (!isValid) {
            InversionesOmega.utils.showToast('Por favor corrige los errores en el formulario', 'error');
        }

        return isValid;
    }
};

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    InversionesOmega.init();
});

// Export functions to global scope for inline event handlers
window.toggleUsuario = UserManagement.toggleUsuario;
window.resetPassword = UserManagement.resetPassword;
window.deleteUsuario = UserManagement.deleteUsuario;
window.InversionesOmega = InversionesOmega;
window.FormValidation = FormValidation;