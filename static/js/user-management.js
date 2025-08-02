// User Management JavaScript

const UserManagement = {
    init: function() {
        this.initSearch();
        this.initFilters();
        this.initEventListeners();
        this.updateStats();
    },

    // Initialize event listeners
    initEventListeners: function() {
        // Clear filters button
        const clearFiltersBtn = document.getElementById('clearFiltersBtn');
        if (clearFiltersBtn) {
            clearFiltersBtn.addEventListener('click', this.clearFilters);
        }

        // Toggle user buttons
        document.addEventListener('click', function(e) {
            if (e.target.closest('.toggle-user-btn')) {
                const userId = e.target.closest('.toggle-user-btn').getAttribute('data-user-id');
                UserManagement.toggleUsuario(userId);
            }
        });

        // Reset password buttons
        document.addEventListener('click', function(e) {
            if (e.target.closest('.reset-password-btn')) {
                const userId = e.target.closest('.reset-password-btn').getAttribute('data-user-id');
                UserManagement.resetPassword(userId);
            }
        });

        // Delete user buttons
        document.addEventListener('click', function(e) {
            if (e.target.closest('.delete-user-btn')) {
                const userId = e.target.closest('.delete-user-btn').getAttribute('data-user-id');
                UserManagement.deleteUsuario(userId);
            }
        });
    },

    // Initialize search functionality
    initSearch: function() {
        const searchInput = document.getElementById('searchUsers');
        if (searchInput) {
            searchInput.addEventListener('input', function() {
                UserManagement.filterTable();
            });
        }
    },

    // Initialize filter functionality
    initFilters: function() {
        const roleFilter = document.getElementById('filterRole');
        const statusFilter = document.getElementById('filterStatus');

        if (roleFilter) {
            roleFilter.addEventListener('change', function() {
                UserManagement.filterTable();
            });
        }

        if (statusFilter) {
            statusFilter.addEventListener('change', function() {
                UserManagement.filterTable();
            });
        }
    },

    // Filter table based on search and filters
    filterTable: function() {
        const searchTerm = document.getElementById('searchUsers').value.toLowerCase();
        const roleFilter = document.getElementById('filterRole').value;
        const statusFilter = document.getElementById('filterStatus').value;
        const rows = document.querySelectorAll('#usersTable tbody tr[data-user-id]');

        let visibleCount = 0;

        rows.forEach(row => {
            const username = row.querySelector('td:first-child').textContent.toLowerCase();
            const fullName = row.querySelector('td:nth-child(2)').textContent.toLowerCase();
            const email = row.querySelector('td:nth-child(3)').textContent.toLowerCase();
            const role = row.getAttribute('data-role');
            const status = row.getAttribute('data-status');

            const matchesSearch = username.includes(searchTerm) || 
                                fullName.includes(searchTerm) || 
                                email.includes(searchTerm);
            const matchesRole = !roleFilter || role === roleFilter;
            const matchesStatus = !statusFilter || status === statusFilter;

            if (matchesSearch && matchesRole && matchesStatus) {
                row.style.display = '';
                visibleCount++;
            } else {
                row.style.display = 'none';
            }
        });

        // Show/hide no results message
        this.toggleNoResultsMessage(visibleCount === 0);
    },

    // Toggle no results message
    toggleNoResultsMessage: function(show) {
        let noResultsRow = document.getElementById('noResultsRow');
        
        if (show && !noResultsRow) {
            noResultsRow = document.createElement('tr');
            noResultsRow.id = 'noResultsRow';
            noResultsRow.innerHTML = `
                <td colspan="8" class="text-center text-muted py-4">
                    <i class="fas fa-search fa-3x mb-3 d-block"></i>
                    No se encontraron usuarios que coincidan con los criterios de búsqueda
                </td>
            `;
            document.querySelector('#usersTable tbody').appendChild(noResultsRow);
        } else if (!show && noResultsRow) {
            noResultsRow.remove();
        }
    },

    // Clear all filters
    clearFilters: function() {
        document.getElementById('searchUsers').value = '';
        document.getElementById('filterRole').value = '';
        document.getElementById('filterStatus').value = '';
        UserManagement.filterTable();
    },

    // Update statistics
    updateStats: function() {
        const rows = document.querySelectorAll('#usersTable tbody tr[data-role]');
        let totalUsers = rows.length;
        let activeUsers = 0;
        let supervisors = 0;
        let contadores = 0;

        rows.forEach(row => {
            const role = row.getAttribute('data-role');
            const status = row.getAttribute('data-status');

            if (status === 'activo') activeUsers++;
            if (role === 'supervisor') supervisors++;
            if (role === 'contador') contadores++;
        });

        // Update stats cards if they exist
        this.updateStatCard('Total Usuarios', totalUsers);
        this.updateStatCard('Usuarios Activos', activeUsers);
        this.updateStatCard('Supervisores', supervisors);
        this.updateStatCard('Contadores', contadores);
    },

    // Update individual stat card
    updateStatCard: function(title, value) {
        const cards = document.querySelectorAll('.stats-card');
        cards.forEach(card => {
            const cardTitle = card.querySelector('h6');
            if (cardTitle && cardTitle.textContent.trim() === title) {
                const valueElement = card.querySelector('h3');
                if (valueElement) {
                    valueElement.textContent = value;
                }
            }
        });
    },

    // Toggle user active status
    toggleUsuario: function(userId) {
        if (!confirm('¿Estás seguro de cambiar el estado de este usuario?')) {
            return;
        }

        const button = event.target.closest('button');
        const originalContent = button.innerHTML;
        button.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
        button.disabled = true;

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
            button.innerHTML = originalContent;
            button.disabled = false;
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

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    if (document.getElementById('usersTable')) {
        UserManagement.init();
    }
});

// Export to global scope
window.UserManagement = UserManagement;