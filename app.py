"""
Application Flask principale pour CryptoShield
Interface web pour tester CoinJoin sur Bitcoin testnet
"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_socketio import SocketIO, emit
import os
import json
from datetime import datetime
from dotenv import load_dotenv

from crypto.coinjoin import CoinJoinManager
from crypto.wallet import BitcoinWallet
from crypto.testnet import TestnetConnection
from crypto.faucet_helper import FaucetHelper

# Charger les variables d'environnement
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
socketio = SocketIO(app, cors_allowed_origins="*")

# Filtres personnalisés pour les templates
@app.template_filter('datetime')
def datetime_filter(timestamp):
    """Filtre pour formater les timestamps"""
    if timestamp is None:
        return "N/A"
    
    # Si c'est un timestamp (float/int), le convertir en datetime
    if isinstance(timestamp, (int, float)):
        dt = datetime.fromtimestamp(timestamp)
    else:
        dt = timestamp
    
    # Formater en français
    return dt.strftime("%d/%m/%Y à %H:%M:%S")

@app.template_filter('enumerate')
def enumerate_filter(iterable):
    """Filtre pour énumérer les éléments d'une liste"""
    return list(enumerate(iterable))

# Initialiser les gestionnaires
coinjoin_manager = CoinJoinManager()
testnet_connection = TestnetConnection()
wallet = BitcoinWallet()
faucet_helper = FaucetHelper()

# Ajouter des fonctions globales aux templates
@app.context_processor
def utility_processor():
    """Ajouter des fonctions utilitaires aux templates"""
    return {
        'enumerate': enumerate,
        'len': len,
        'range': range
    }

@app.route('/')
def index():
    """Page d'accueil"""
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    """Tableau de bord principal"""
    # Obtenir les statistiques
    stats = coinjoin_manager.get_statistics()
    
    # Obtenir toutes les sessions
    sessions = coinjoin_manager.get_all_sessions()
    
    return render_template('dashboard.html', stats=stats, sessions=sessions)

@app.route('/create-session', methods=['GET', 'POST'])
def create_session():
    """Créer une nouvelle session CoinJoin"""
    if request.method == 'POST':
        try:
            amount = float(request.form['amount'])
            num_participants = int(request.form.get('num_participants', 3))
            
            session_id = coinjoin_manager.create_session(amount, num_participants)
            
            flash(f'Session CoinJoin créée avec succès! ID: {session_id}', 'success')
            return redirect(url_for('session_details', session_id=session_id))
            
        except ValueError as e:
            flash(f'Erreur: {str(e)}', 'error')
        except Exception as e:
            flash(f'Erreur inattendue: {str(e)}', 'error')
    
    return render_template('create_session.html')

@app.route('/session/<session_id>')
def session_details(session_id):
    """Détails d'une session CoinJoin"""
    session_info = coinjoin_manager.get_session_info(session_id)
    
    if not session_info:
        flash('Session non trouvée', 'error')
        return redirect(url_for('dashboard'))
    
    # Analyser l'anonymat si la session est terminée
    anonymity_analysis = None
    if session_info['status'] == 'COMPLETED':
        anonymity_analysis = coinjoin_manager.analyze_anonymity(session_id)
    
    return render_template('session_details.html', 
                         session=session_info, 
                         analysis=anonymity_analysis)

@app.route('/session/<session_id>/manage')
def manage_session(session_id):
    """Gérer une session CoinJoin (ajouter participants, exécuter)"""
    session_info = coinjoin_manager.get_session_info(session_id)
    
    if not session_info:
        flash('Session non trouvée', 'error')
        return redirect(url_for('dashboard'))
    
    return render_template('manage_session.html', session=session_info)

@app.route('/api/sessions')
def api_sessions():
    """API pour obtenir toutes les sessions"""
    sessions = coinjoin_manager.get_all_sessions()
    return jsonify(sessions)

@app.route('/api/session/<session_id>')
def api_session(session_id):
    """API pour obtenir une session spécifique"""
    session_info = coinjoin_manager.get_session_info(session_id)
    
    if not session_info:
        return jsonify({'error': 'Session non trouvée'}), 404
    
    return jsonify(session_info)

@app.route('/api/session/<session_id>/execute', methods=['POST'])
def api_execute_session(session_id):
    """API pour exécuter une session CoinJoin"""
    tx_hash = coinjoin_manager.execute_coinjoin(session_id)
    
    if tx_hash:
        return jsonify({
            'success': True,
            'transaction_hash': tx_hash,
            'message': 'Transaction CoinJoin exécutée avec succès'
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Impossible d\'exécuter la transaction'
        }), 400

@app.route('/api/session/<session_id>/analyze')
def api_analyze_session(session_id):
    """API pour analyser l'anonymat d'une session"""
    analysis = coinjoin_manager.analyze_anonymity(session_id)
    return jsonify(analysis)

@app.route('/api/session/<session_id>/join', methods=['POST'])
def api_join_session(session_id):
    """API pour rejoindre une session CoinJoin"""
    try:
        data = request.get_json()
        participant_address = data.get('address')
        amount = float(data.get('amount'))
        
        if not participant_address:
            return jsonify({'error': 'Adresse requise'}), 400
        
        success = coinjoin_manager.join_session(session_id, participant_address, amount)
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Session rejoint avec succès'
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Impossible de rejoindre la session'
            }), 400
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400



@app.route('/api/statistics')
def api_statistics():
    """API pour obtenir les statistiques"""
    stats = coinjoin_manager.get_statistics()
    return jsonify(stats)

@app.route('/wallet')
def wallet_page():
    """Page du portefeuille"""
    balance = wallet.get_balance()
    addresses = wallet.get_all_addresses()
    utxos = wallet.get_available_utxos()
    
    return render_template('wallet.html', 
                         balance=balance, 
                         addresses=addresses, 
                         utxos=utxos)

@app.route('/api/wallet/generate-address', methods=['POST'])
def api_generate_address():
    """API pour générer une nouvelle adresse"""
    try:
        addresses = wallet.get_all_addresses()
        index = len(addresses)
        address = wallet.generate_address(index)
        return jsonify({
            'success': True,
            'address': address,
            'index': index
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 400

@app.route('/api/wallet/balance/<address>')
def api_address_balance(address):
    """API pour obtenir le solde d'une adresse"""
    try:
        balance = testnet_connection.get_balance(address)
        return jsonify({
            'address': address,
            'balance': balance
        })
    except Exception as e:
        return jsonify({
            'error': str(e)
        }), 400

# Routes API pour les faucets
@app.route('/api/faucet/request', methods=['POST'])
def request_faucet_funds():
    """API pour demander des fonds via un faucet"""
    try:
        data = request.get_json()
        address = data.get('address')
        faucet = data.get('faucet', 'Mempool Faucet')
        
        if not address:
            return jsonify({
                'success': False,
                'error': 'Adresse requise'
            }), 400
        
        result = faucet_helper.request_funds(address, faucet)
        return jsonify(result)
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/faucet/balance/<address>')
def get_faucet_balance(address):
    """API pour vérifier le solde via les APIs de faucet"""
    try:
        result = faucet_helper.get_balance(address)
        return jsonify(result)
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/faucet/status')
def get_faucet_status():
    """API pour obtenir le statut des faucets"""
    try:
        faucets = faucet_helper.get_available_faucets()
        for faucet in faucets:
            faucet['status'] = faucet_helper.check_faucet_status(faucet['name'])
        
        return jsonify({
            'success': True,
            'faucets': faucets
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/faucet/explorers/<address>')
def get_explorer_links(address):
    """API pour obtenir les liens des explorateurs"""
    try:
        explorers = faucet_helper.get_explorer_links(address)
        return jsonify({
            'success': True,
            'explorers': explorers
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/testnet')
def testnet_page():
    """Page d'informations sur le testnet"""
    faucet_info = testnet_connection.get_testnet_faucet()
    return render_template('testnet.html', faucet_info=faucet_info)

@app.route('/faucet')
def faucet_page():
    """Page pour obtenir des bitcoins de test"""
    # Obtenir les données pour la page
    faucets = faucet_helper.get_available_faucets()
    quick_start = faucet_helper.get_quick_start_guide()
    troubleshooting = faucet_helper.get_troubleshooting_guide()
    
    # Vérifier le statut des faucets
    for faucet in faucets:
        faucet['status'] = faucet_helper.check_faucet_status(faucet['name'])
    
    # Obtenir les liens des explorateurs (exemple avec une adresse)
    explorers = faucet_helper.get_explorer_links("mipcBbFg9gMiCh81Kj8tqqdgoZub1ZJRfn")
    
    return render_template('faucet.html', 
                         faucets=faucets,
                         quick_start=quick_start,
                         troubleshooting=troubleshooting,
                         explorers=explorers)

@app.route('/about')
def about():
    """Page à propos"""
    return render_template('about.html')

# WebSocket events
@socketio.on('connect')
def handle_connect():
    """Gérer la connexion WebSocket"""
    emit('status', {'message': 'Connecté à CryptoShield'})

@socketio.on('join_session')
def handle_join_session(data):
    """Rejoindre une session via WebSocket"""
    session_id = data.get('session_id')
    participant_address = data.get('address')
    amount = data.get('amount')
    
    if coinjoin_manager.join_session(session_id, participant_address, amount):
        emit('session_joined', {
            'session_id': session_id,
            'message': 'Session rejoint avec succès'
        })
    else:
        emit('session_error', {
            'session_id': session_id,
            'error': 'Impossible de rejoindre la session'
        })

@socketio.on('execute_session')
def handle_execute_session(data):
    """Exécuter une session via WebSocket"""
    session_id = data.get('session_id')
    tx_hash = coinjoin_manager.execute_coinjoin(session_id)
    
    if tx_hash:
        emit('session_executed', {
            'session_id': session_id,
            'transaction_hash': tx_hash,
            'message': 'Transaction exécutée avec succès'
        })
    else:
        emit('session_error', {
            'session_id': session_id,
            'error': 'Impossible d\'exécuter la session'
        })

if __name__ == '__main__':
    # Créer les dossiers nécessaires
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    os.makedirs('static/css', exist_ok=True)
    os.makedirs('static/js', exist_ok=True)
    
    print("🚀 Démarrage de CryptoShield...")
    print("📱 Interface web disponible sur: http://localhost:5000")
    
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
