// CryptoShield - JavaScript principal

// Initialisation Socket.IO
const socket = io();

// Événements Socket.IO
socket.on('connect', function() {
    console.log('Connecté à CryptoShield');
    showNotification('Connecté à CryptoShield', 'success');
});

socket.on('disconnect', function() {
    console.log('Déconnecté de CryptoShield');
    showNotification('Déconnecté de CryptoShield', 'warning');
});

socket.on('session_joined', function(data) {
    showNotification(data.message, 'success');
    updateSessionStatus(data.session_id, 'active');
});

socket.on('session_executed', function(data) {
    showNotification(data.message, 'success');
    updateSessionStatus(data.session_id, 'completed');
    if (data.transaction_hash) {
        showTransactionHash(data.transaction_hash);
    }
});

socket.on('session_error', function(data) {
    showNotification(data.error, 'error');
});

// Fonctions utilitaires
function showNotification(message, type = 'info') {
    const alertClass = type === 'error' ? 'danger' : type;
    const icon = type === 'error' ? 'exclamation-triangle' : 
                 type === 'success' ? 'check-circle' : 'info-circle';
    
    const alertHtml = `
        <div class="alert alert-${alertClass} alert-dismissible fade show" role="alert">
            <i class="fas fa-${icon} me-2"></i>
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    
    const container = document.querySelector('.container');
    if (container) {
        container.insertAdjacentHTML('afterbegin', alertHtml);
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            const alert = document.querySelector('.alert');
            if (alert) {
                alert.remove();
            }
        }, 5000);
    }
}

function updateSessionStatus(sessionId, status) {
    const sessionRow = document.querySelector(`[data-session-id="${sessionId}"]`);
    if (sessionRow) {
        const statusCell = sessionRow.querySelector('.session-status');
        if (statusCell) {
            statusCell.className = `badge bg-${getStatusColor(status)} session-status`;
            statusCell.innerHTML = `<i class="fas fa-${getStatusIcon(status)} me-1"></i>${getStatusText(status)}`;
        }
    }
}

function getStatusColor(status) {
    switch (status) {
        case 'completed': return 'success';
        case 'active': return 'warning';
        case 'pending': return 'info';
        case 'failed': return 'danger';
        default: return 'secondary';
    }
}

function getStatusIcon(status) {
    switch (status) {
        case 'completed': return 'check';
        case 'active': return 'play';
        case 'pending': return 'clock';
        case 'failed': return 'times';
        default: return 'question';
    }
}

function getStatusText(status) {
    switch (status) {
        case 'completed': return 'Terminée';
        case 'active': return 'Active';
        case 'pending': return 'En attente';
        case 'failed': return 'Échouée';
        default: return 'Inconnu';
    }
}

function showTransactionHash(txHash) {
    const modalHtml = `
        <div class="modal fade" id="txHashModal" tabindex="-1">
            <div class="modal-dialog">
                <div class="modal-content bg-dark">
                    <div class="modal-header">
                        <h5 class="modal-title">
                            <i class="fas fa-hashtag me-2"></i>Hash de transaction
                        </h5>
                        <button type="button" class="btn-close btn-close-white" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <p class="text-muted">Transaction CoinJoin exécutée avec succès!</p>
                        <div class="tx-hash">${txHash}</div>
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Fermer</button>
                        <button type="button" class="btn btn-primary" onclick="copyToClipboard('${txHash}')">
                            <i class="fas fa-copy me-2"></i>Copier
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', modalHtml);
    const modal = new bootstrap.Modal(document.getElementById('txHashModal'));
    modal.show();
    
    // Clean up modal after it's hidden
    document.getElementById('txHashModal').addEventListener('hidden.bs.modal', function() {
        this.remove();
    });
}

function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        showNotification('Hash copié dans le presse-papiers!', 'success');
    }).catch(() => {
        showNotification('Erreur lors de la copie', 'error');
    });
}

// Animations et effets visuels
document.addEventListener('DOMContentLoaded', function() {
    // Animation d'apparition des cartes
    const cards = document.querySelectorAll('.card');
    cards.forEach((card, index) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        
        setTimeout(() => {
            card.style.transition = 'all 0.5s ease';
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }, index * 100);
    });
    
    // Effet de hover sur les boutons
    const buttons = document.querySelectorAll('.btn');
    buttons.forEach(button => {
        button.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-2px)';
        });
        
        button.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    });
    
    // Auto-refresh des données (optionnel)
    if (window.location.pathname === '/dashboard') {
        setInterval(() => {
            refreshDashboardData();
        }, 30000); // Refresh toutes les 30 secondes
    }
});

// Fonction de rafraîchissement des données du tableau de bord
async function refreshDashboardData() {
    try {
        const response = await fetch('/api/statistics');
        const stats = await response.json();
        
        // Mettre à jour les statistiques
        updateStatistics(stats);
        
    } catch (error) {
        console.error('Erreur lors du rafraîchissement:', error);
    }
}

function updateStatistics(stats) {
    // Mettre à jour les compteurs
    const totalSessions = document.querySelector('[data-stat="total-sessions"]');
    if (totalSessions) {
        totalSessions.textContent = stats.total_sessions || 0;
    }
    
    const completedSessions = document.querySelector('[data-stat="completed-sessions"]');
    if (completedSessions) {
        completedSessions.textContent = stats.completed_sessions || 0;
    }
    
    const avgAnonymity = document.querySelector('[data-stat="avg-anonymity"]');
    if (avgAnonymity) {
        avgAnonymity.textContent = (stats.average_anonymity_set || 0).toFixed(1);
    }
    
    const successRate = document.querySelector('[data-stat="success-rate"]');
    if (successRate) {
        successRate.textContent = ((stats.success_rate || 0) * 100).toFixed(1) + '%';
    }
}

// Gestion des formulaires
function validateCoinJoinForm() {
    const amount = document.getElementById('amount');
    const numParticipants = document.getElementById('num_participants');
    
    if (!amount || !numParticipants) return true;
    
    const amountValue = parseFloat(amount.value);
    const participantsValue = parseInt(numParticipants.value);
    
    if (amountValue < 0.001 || amountValue > 1.0) {
        showNotification('Le montant doit être entre 0.001 et 1.0 BTC', 'error');
        return false;
    }
    
    if (participantsValue < 3 || participantsValue > 10) {
        showNotification('Le nombre de participants doit être entre 3 et 10', 'error');
        return false;
    }
    
    return true;
}

// Fonction pour simuler une session CoinJoin
async function simulateCoinJoinSession() {
    const simulateBtn = document.getElementById('simulateBtn');
    if (simulateBtn) {
        simulateBtn.disabled = true;
        simulateBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Simulation en cours...';
        
        try {
            const response = await fetch('/api/simulate?num_sessions=5');
            const data = await response.json();
            
            if (data.success) {
                showNotification(data.message, 'success');
                setTimeout(() => {
                    location.reload();
                }, 1000);
            } else {
                showNotification('Erreur lors de la simulation: ' + data.error, 'error');
            }
        } catch (error) {
            showNotification('Erreur de connexion', 'error');
        } finally {
            simulateBtn.disabled = false;
            simulateBtn.innerHTML = '<i class="fas fa-play me-2"></i>Simuler 5 sessions';
        }
    }
}

// Fonction pour exécuter une session
async function executeSession(sessionId) {
    const executeBtn = document.querySelector(`[data-session-id="${sessionId}"]`);
    if (executeBtn) {
        executeBtn.disabled = true;
        executeBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
        
        try {
            const response = await fetch(`/api/session/${sessionId}/execute`, {
                method: 'POST'
            });
            const data = await response.json();
            
            if (data.success) {
                showNotification(data.message, 'success');
                setTimeout(() => {
                    location.reload();
                }, 1000);
            } else {
                showNotification('Erreur: ' + data.error, 'error');
            }
        } catch (error) {
            showNotification('Erreur de connexion', 'error');
        }
    }
}

// Export des fonctions pour utilisation globale
window.CryptoShield = {
    showNotification,
    simulateCoinJoinSession,
    executeSession,
    validateCoinJoinForm,
    copyToClipboard
};
