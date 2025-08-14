"""
Module CoinJoin - Implémentation de la technique d'anonymisation Bitcoin
"""

import hashlib
import json
import time
import random
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from .wallet import BitcoinWallet
from .testnet import TestnetConnection

@dataclass
class CoinJoinSession:
    """Session CoinJoin"""
    session_id: str
    participants: List[str]
    amounts: List[float]
    status: str  # 'pending', 'active', 'completed', 'failed'
    created_at: float
    completed_at: Optional[float] = None
    transaction_hash: Optional[str] = None

class CoinJoinManager:
    """Gestionnaire de sessions CoinJoin"""
    
    def __init__(self):
        self.sessions: Dict[str, CoinJoinSession] = {}
        self.testnet = TestnetConnection()
        self.min_participants = 3
        self.max_participants = 10
        self.min_amount = 0.001
        self.max_amount = 1.0
        
    def create_session(self, amount: float, num_participants: int = None) -> str:
        """Créer une nouvelle session CoinJoin"""
        if num_participants is None:
            num_participants = random.randint(self.min_participants, self.max_participants)
            
        if num_participants < self.min_participants or num_participants > self.max_participants:
            raise ValueError(f"Nombre de participants doit être entre {self.min_participants} et {self.max_participants}")
            
        if amount < self.min_amount or amount > self.max_amount:
            raise ValueError(f"Montant doit être entre {self.min_amount} et {self.max_amount} BTC")
        
        session_id = self._generate_session_id()
        
        # Simuler des participants
        participants = [f"participant_{i}" for i in range(num_participants)]
        amounts = [amount] * num_participants
        
        session = CoinJoinSession(
            session_id=session_id,
            participants=participants,
            amounts=amounts,
            status='pending',
            created_at=time.time()
        )
        
        self.sessions[session_id] = session
        return session_id
    
    def _generate_session_id(self) -> str:
        """Générer un ID unique pour la session"""
        timestamp = str(int(time.time() * 1000))
        random_part = str(random.randint(1000, 9999))
        return f"cj_{timestamp}_{random_part}"
    
    def join_session(self, session_id: str, participant_address: str, amount: float) -> bool:
        """Rejoindre une session CoinJoin existante"""
        if session_id not in self.sessions:
            return False
            
        session = self.sessions[session_id]
        
        if session.status != 'pending':
            return False
            
        if len(session.participants) >= self.max_participants:
            return False
            
        # Vérifier que le montant est compatible
        if abs(amount - session.amounts[0]) > 0.0001:  # Tolérance de 0.0001 BTC
            return False
            
        session.participants.append(participant_address)
        session.amounts.append(amount)
        
        # Si on a assez de participants, démarrer la session
        if len(session.participants) >= self.min_participants:
            session.status = 'active'
            
        return True
    
    def execute_coinjoin(self, session_id: str) -> Optional[str]:
        """Exécuter la transaction CoinJoin"""
        if session_id not in self.sessions:
            return None
            
        session = self.sessions[session_id]
        
        if session.status != 'active':
            return None
            
        try:
            # Simuler la création de la transaction CoinJoin
            tx_hash = self._simulate_coinjoin_transaction(session)
            
            session.status = 'completed'
            session.completed_at = time.time()
            session.transaction_hash = tx_hash
            
            return tx_hash
            
        except Exception as e:
            session.status = 'failed'
            print(f"Erreur lors de l'exécution CoinJoin: {e}")
            return None
    
    def _simulate_coinjoin_transaction(self, session: CoinJoinSession) -> str:
        """Simuler une transaction CoinJoin"""
        # Créer un hash de transaction simulé
        data = f"{session.session_id}_{time.time()}_{random.random()}"
        tx_hash = hashlib.sha256(data.encode()).hexdigest()
        
        # Simuler un délai de traitement
        time.sleep(0.5)
        
        return tx_hash
    
    def get_session_info(self, session_id: str) -> Optional[Dict]:
        """Obtenir les informations d'une session"""
        if session_id not in self.sessions:
            return None
            
        session = self.sessions[session_id]
        
        return {
            'session_id': session.session_id,
            'participants': session.participants,
            'amounts': session.amounts,
            'status': session.status,
            'created_at': session.created_at,
            'completed_at': session.completed_at,
            'transaction_hash': session.transaction_hash,
            'anonymity_set': len(session.participants) if session.status == 'completed' else 0
        }
    
    def get_all_sessions(self) -> List[Dict]:
        """Obtenir toutes les sessions"""
        return [self.get_session_info(session_id) for session_id in self.sessions.keys()]
    
    def analyze_anonymity(self, session_id: str) -> Dict:
        """Analyser le niveau d'anonymat d'une session"""
        session_info = self.get_session_info(session_id)
        
        if not session_info:
            return {'error': 'Session non trouvée'}
            
        if session_info['status'] != 'completed':
            return {'error': 'Session non terminée'}
        
        num_participants = len(session_info['participants'])
        anonymity_set = session_info['anonymity_set']
        
        # Calculer les métriques d'anonymat
        anonymity_score = min(anonymity_set / 10.0, 1.0)  # Score normalisé
        privacy_level = self._calculate_privacy_level(anonymity_set)
        
        return {
            'session_id': session_id,
            'anonymity_set': anonymity_set,
            'anonymity_score': anonymity_score,
            'privacy_level': privacy_level,
            'participants_count': num_participants,
            'analysis': {
                'high_privacy': anonymity_set >= 5,
                'medium_privacy': 3 <= anonymity_set < 5,
                'low_privacy': anonymity_set < 3
            }
        }
    
    def _calculate_privacy_level(self, anonymity_set: int) -> str:
        """Calculer le niveau de confidentialité"""
        if anonymity_set >= 5:
            return "Élevé"
        elif anonymity_set >= 3:
            return "Moyen"
        else:
            return "Faible"
    
    def simulate_multiple_coinjoins(self, num_sessions: int = 5) -> List[Dict]:
        """Simuler plusieurs sessions CoinJoin pour tester"""
        results = []
        
        for i in range(num_sessions):
            # Créer une session avec un montant aléatoire
            amount = random.uniform(self.min_amount, self.max_amount)
            num_participants = random.randint(self.min_participants, self.max_participants)
            
            session_id = self.create_session(amount, num_participants)
            
            # Simuler des participants qui rejoignent
            for j in range(num_participants - 1):
                participant_address = f"test_address_{i}_{j}"
                self.join_session(session_id, participant_address, amount)
            
            # Exécuter la session
            tx_hash = self.execute_coinjoin(session_id)
            
            # Analyser l'anonymat
            analysis = self.analyze_anonymity(session_id)
            
            results.append({
                'session_id': session_id,
                'amount': amount,
                'participants': num_participants,
                'transaction_hash': tx_hash,
                'analysis': analysis
            })
        
        return results
    
    def get_statistics(self) -> Dict:
        """Obtenir des statistiques sur toutes les sessions"""
        all_sessions = self.get_all_sessions()
        
        if not all_sessions:
            return {'error': 'Aucune session trouvée'}
        
        total_sessions = len(all_sessions)
        completed_sessions = len([s for s in all_sessions if s['status'] == 'completed'])
        failed_sessions = len([s for s in all_sessions if s['status'] == 'failed'])
        
        total_participants = sum(len(s['participants']) for s in all_sessions)
        total_amount = sum(sum(s['amounts']) for s in all_sessions)
        
        avg_anonymity_set = 0
        if completed_sessions > 0:
            avg_anonymity_set = sum(s['anonymity_set'] for s in all_sessions if s['status'] == 'completed') / completed_sessions
        
        return {
            'total_sessions': total_sessions,
            'completed_sessions': completed_sessions,
            'failed_sessions': failed_sessions,
            'success_rate': completed_sessions / total_sessions if total_sessions > 0 else 0,
            'total_participants': total_participants,
            'total_amount': total_amount,
            'average_anonymity_set': avg_anonymity_set
        }
