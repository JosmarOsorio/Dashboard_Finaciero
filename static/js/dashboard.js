// Dashboard specific JavaScript

const Dashboard = {
    charts: {},
    
    init: function() {
        this.initCharts();
        this.loadDashboardData();
        this.initRefreshButton();
    },

    // Initialize all charts
    initCharts: function() {
        this.initCashFlowChart();
        this.initExpensesChart();
    },

    // Cash flow chart
    initCashFlowChart: function() {
        const ctx = document.getElementById('cashFlowChart');
        if (!ctx) return;

        this.charts.cashFlow = new Chart(ctx, {
            type: 'line',
            data: {
                labels: ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio'],
                datasets: [{
                    label: 'Ingresos',
                    data: [120000, 135000, 125000, 140000, 125430, 130000],
                    borderColor: '#27ae60',
                    backgroundColor: 'rgba(39, 174, 96, 0.1)',
                    tension: 0.4,
                    fill: true
                }, {
                    label: 'Gastos',
                    data: [80000, 95000, 85000, 100000, 89250, 95000],
                    borderColor: '#e74c3c',
                    backgroundColor: 'rgba(231, 76, 60, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                interaction: {
                    intersect: false,
                    mode: 'index'
                },
                plugins: {
                    legend: {
                        position: 'top',
                        labels: {
                            usePointStyle: true,
                            padding: 20
                        }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',
                        titleColor: '#fff',
                        bodyColor: '#fff',
                        borderColor: '#ddd',
                        borderWidth: 1,
                        callbacks: {
                            label: function(context) {
                                return context.dataset.label + ': ' + 
                                       InversionesOmega.utils.formatCurrency(context.parsed.y);
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        grid: {
                            display: false
                        }
                    },
                    y: {
                        beginAtZero: true,
                        grid: {
                            color: 'rgba(0, 0, 0, 0.1)'
                        },
                        ticks: {
                            callback: function(value) {
                                return InversionesOmega.utils.formatCurrency(value);
                            }
                        }
                    }
                },
                animation: {
                    duration: 2000,
                    easing: 'easeInOutQuart'
                }
            }
        });
    },

    // Expenses pie chart
    initExpensesChart: function() {
        const ctx = document.getElementById('expensesChart');
        if (!ctx) return;

        this.charts.expenses = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: ['Operaciones', 'Marketing', 'Personal', 'Tecnología', 'Otros'],
                datasets: [{
                    data: [35, 25, 20, 15, 5],
                    backgroundColor: [
                        '#3498db',
                        '#e74c3c',
                        '#f39c12',
                        '#27ae60',
                        '#9b59b6'
                    ],
                    borderWidth: 0,
                    hoverBorderWidth: 3,
                    hoverBorderColor: '#fff'
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                cutout: '60%',
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: {
                            padding: 20,
                            usePointStyle: true
                        }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',
                        titleColor: '#fff',
                        bodyColor: '#fff',
                        callbacks: {
                            label: function(context) {
                                return context.label + ': ' + context.parsed + '%';
                            }
                        }
                    }
                },
                animation: {
                    animateRotate: true,
                    duration: 2000
                }
            }
        });
    },

    // Load dashboard data from server
    loadDashboardData: function() {
        // This would typically fetch real data from your Django backend
        // For now, we'll simulate it
        this.updateStatsCards();
        this.loadRecentActivity();
    },

    // Update statistics cards
    updateStatsCards: function() {
        const stats = {
            ingresos: 125430,
            gastos: 89250,
            balance: 36180,
            transacciones: 247
        };

        // Update cards with animation
        this.animateValue('ingresos-amount', 0, stats.ingresos, 2000);
        this.animateValue('gastos-amount', 0, stats.gastos, 2000);
        this.animateValue('balance-amount', 0, stats.balance, 2000);
        this.animateValue('transacciones-amount', 0, stats.transacciones, 2000);
    },

    // Animate number counting
    animateValue: function(elementId, start, end, duration) {
        const element = document.getElementById(elementId);
        if (!element) return;

        const range = end - start;
        const increment = end > start ? 1 : -1;
        const stepTime = Math.abs(Math.floor(duration / range));
        let current = start;
        
        const timer = setInterval(function() {
            current += increment;
            if (elementId.includes('amount')) {
                element.textContent = InversionesOmega.utils.formatCurrency(current);
            } else {
                element.textContent = current.toLocaleString();
            }
            
            if (current === end) {
                clearInterval(timer);
            }
        }, stepTime);
    },

    // Load recent activity
    loadRecentActivity: function() {
        // Simulate loading recent activity
        const activities = [
            {
                icon: 'fas fa-plus-circle text-success',
                text: 'Ingreso registrado: $5,000',
                time: 'Hace 2 horas'
            },
            {
                icon: 'fas fa-minus-circle text-danger',
                text: 'Gasto registrado: $1,200',
                time: 'Hace 4 horas'
            },
            {
                icon: 'fas fa-user text-info',
                text: 'Nuevo usuario creado',
                time: 'Ayer'
            }
        ];

        const activityContainer = document.getElementById('recent-activity');
        if (activityContainer) {
            activityContainer.innerHTML = activities.map(activity => `
                <div class="list-group-item d-flex justify-content-between align-items-center">
                    <div>
                        <i class="${activity.icon} me-2"></i>
                        <small>${activity.text}</small>
                    </div>
                    <small class="text-muted">${activity.time}</small>
                </div>
            `).join('');
        }
    },

    // Initialize refresh button
    initRefreshButton: function() {
        const refreshBtn = document.getElementById('refresh-dashboard');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => {
                const originalContent = InversionesOmega.utils.showLoading(refreshBtn);
                
                setTimeout(() => {
                    this.loadDashboardData();
                    this.updateCharts();
                    InversionesOmega.utils.hideLoading(refreshBtn, originalContent);
                    InversionesOmega.utils.showToast('Dashboard actualizado', 'success');
                }, 1500);
            });
        }
    },

    // Update charts with new data
    updateCharts: function() {
        // Update cash flow chart
        if (this.charts.cashFlow) {
            // Simulate new data
            const newData = [
                [125000, 140000, 130000, 145000, 135430, 140000],
                [85000, 100000, 90000, 105000, 94250, 100000]
            ];
            
            this.charts.cashFlow.data.datasets[0].data = newData[0];
            this.charts.cashFlow.data.datasets[1].data = newData[1];
            this.charts.cashFlow.update('active');
        }

        // Update expenses chart
        if (this.charts.expenses) {
            const newData = [40, 20, 25, 10, 5];
            this.charts.expenses.data.datasets[0].data = newData;
            this.charts.expenses.update('active');
        }
    }
};

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    if (document.getElementById('cashFlowChart') || document.getElementById('expensesChart')) {
        Dashboard.init();
    }
});

// Export to global scope
window.Dashboard = Dashboard;