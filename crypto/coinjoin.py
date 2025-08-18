"""
Module CoinJoin - Implémentation de la technique d'anonymisation Bitcoin avec persistance Prisma
"""

import hashlib
import json
import time
import random
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
from .wallet import BitcoinWallet
from .testnet import TestnetConnection
from .database import get_db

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
    """Gestionnaire de sessions CoinJoin avec persistance Prisma"""
    
    def __init__(self):
        self.testnet = TestnetConnection()
        self.db = get_db()
        self.min_participants = 3
        self.max_participants = 10
        self.min_amount = 0.001
        self.max_amount = 1.0
        
    def create_session(self, amount: float, num_participants: int = None) -> str:
        """Créer une nouvelle session CoinJoin avec persistance"""
        if num_participants is None:
            num_participants = random.randint(self.min_participants, self.max_participants)
            
        if num_participants < self.min_participants or num_participants > self.max_participants:
            raise ValueError(f"Nombre de participants doit être entre {self.min_participants} et {self.max_participants}")
            
        if amount < self.min_amount or amount > self.max_amount:
            raise ValueError(f"Montant doit être entre {self.min_amount} et {self.max_amount} BTC")
        
        session_id = self._generate_session_id()
        
        try:
            # Créer la session en base de données
            session = self.db.coinjoinsession.create({
                'sessionId': session_id,
                'status': 'PENDING',
                'amount': amount,
                'numParticipants': num_participants
            })
            
            return session_id
            
        except Exception as e:
            print(f"Erreur lors de la création de session: {e}")
            raise
    
    def _generate_session_id(self) -> str:
        """Générer un ID unique pour la session"""
        timestamp = str(int(time.time() * 1000))
        random_part = str(random.randint(1000, 9999))
        return f"cj_{timestamp}_{random_part}"
    
    def join_session(self, session_id: str, participant_address: str, amount: float) -> bool:
        """Rejoindre une session CoinJoin existante"""
        try:
            # Vérifier que la session existe et est en attente
            session = self.db.coinjoinsession.find_unique(where={'sessionId': session_id})
            if not session or session.status != 'PENDING':
                return False
            
            # Vérifier le nombre de participants
            participants_count = self.db.participant.count(where={'sessionId': session.id})
            if participants_count >= self.max_participants:
                return False
            
            # Vérifier que le montant est compatible
            if abs(amount - session.amount) > 0.0001:  # Tolérance de 0.0001 BTC
                return False
            
            # Ajouter le participant
            participant = self.db.participant.create({
                'address': participant_address,
                'amount': amount,
                'sessionId': session.id  # Utiliser l'ID CUID de la session
            })
            
            # Vérifier si on a assez de participants pour activer la session
            new_participants_count = self.db.participant.count(where={'sessionId': session.id})
            if new_participants_count >= self.min_participants:
                self.db.coinjoinsession.update(
                    where={'sessionId': session_id},
                    data={'status': 'ACTIVE'}
                )
            
            return True
            
        except Exception as e:
            print(f"Erreur lors de la participation: {e}")
            return False
    
    def execute_coinjoin(self, session_id: str) -> Optional[str]:
        """Exécuter la transaction CoinJoin"""
        try:
            # Vérifier que la session existe et est active
            session = self.db.coinjoinsession.find_unique(where={'sessionId': session_id})
            if not session or session.status != 'ACTIVE':
                return None
            
            # Simuler la création de la transaction CoinJoin
            tx_hash = self._simulate_coinjoin_transaction(session)
            
            # Mettre à jour la session
            self.db.coinjoinsession.update(
                where={'sessionId': session_id},
                data={
                    'status': 'COMPLETED',
                    'completedAt': datetime.now(),
                    'transactionHash': tx_hash
                }
            )
            
            return tx_hash
            
        except Exception as e:
            # Marquer la session comme échouée
            try:
                self.db.coinjoinsession.update(
                    where={'sessionId': session_id},
                    data={'status': 'FAILED'}
                )
            except:
                pass
            
            print(f"Erreur lors de l'exécution CoinJoin: {e}")
            return None
    
    def _simulate_coinjoin_transaction(self, session) -> str:
        """Simuler une transaction CoinJoin"""
        # Créer un hash de transaction simulé
        data = f"{session.sessionId}_{time.time()}_{random.random()}"
        tx_hash = hashlib.sha256(data.encode()).hexdigest()
        
        # Simuler un délai de traitement
        time.sleep(0.5)
        
        return tx_hash
    
    def get_session_info(self, session_id: str) -> Optional[Dict]:
        """Obtenir les informations d'une session"""
        try:
            session = self.db.coinjoinsession.find_unique(
                where={'sessionId': session_id},
                include={'participants': True}
            )
            
            if not session:
                return None
            
            participants = []
            amounts = []
            for participant in session.participants:
                participants.append(participant.address)
                amounts.append(participant.amount)
            
            return {
                'session_id': session.sessionId,
                'participants': participants,
                'amounts': amounts,
                'amount': session.amount,  # Ajouter le montant de la session
                'status': session.status,
                'created_at': session.createdAt.timestamp(),
                'completed_at': session.completedAt.timestamp() if session.completedAt else None,
                'transaction_hash': session.transactionHash,
                'anonymity_set': len(participants) if session.status == 'COMPLETED' else 0
            }
            
        except Exception as e:
            print(f"Erreur lors de la récupération des infos de session: {e}")
            return None
    
    def get_all_sessions(self) -> List[Dict]:
        """Obtenir toutes les sessions"""
        try:
            sessions = self.db.coinjoinsession.find_many(
                include={'participants': True}
            )
            
            result = []
            for session in sessions:
                participants = []
                amounts = []
                for participant in session.participants:
                    participants.append(participant.address)
                    amounts.append(participant.amount)
                
                result.append({
                    'session_id': session.sessionId,
                    'participants': participants,
                    'amounts': amounts,
                    'amount': session.amount,  # Ajouter le montant de la session
                    'status': session.status,
                    'created_at': session.createdAt.timestamp(),
                    'completed_at': session.completedAt.timestamp() if session.completedAt else None,
                    'transaction_hash': session.transactionHash,
                    'anonymity_set': len(participants) if session.status == 'COMPLETED' else 0
                })
            
            return result
            
        except Exception as e:
            print(f"Erreur lors de la récupération des sessions: {e}")
            return []
    
    def analyze_anonymity(self, session_id: str) -> Dict:
        """Analyser le niveau d'anonymat d'une session"""
        session_info = self.get_session_info(session_id)
        
        if not session_info:
            return {'error': 'Session non trouvée'}
            
        if session_info['status'] != 'COMPLETED':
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
    

    
    def get_statistics(self) -> Dict:
        """Obtenir des statistiques sur toutes les sessions"""
        try:
            all_sessions = self.get_all_sessions()
            
            if not all_sessions:
                return {'error': 'Aucune session trouvée'}
            
            total_sessions = len(all_sessions)
            completed_sessions = len([s for s in all_sessions if s['status'] == 'COMPLETED'])
            failed_sessions = len([s for s in all_sessions if s['status'] == 'FAILED'])
            
            total_participants = sum(len(s['participants']) for s in all_sessions)
            total_amount = sum(sum(s['amounts']) for s in all_sessions)
            
            avg_anonymity_set = 0
            if completed_sessions > 0:
                avg_anonymity_set = sum(s['anonymity_set'] for s in all_sessions if s['status'] == 'COMPLETED') / completed_sessions
            
            return {
                'total_sessions': total_sessions,
                'completed_sessions': completed_sessions,
                'failed_sessions': failed_sessions,
                'success_rate': completed_sessions / total_sessions if total_sessions > 0 else 0,
                'total_participants': total_participants,
                'total_amount': total_amount,
                'average_anonymity_set': avg_anonymity_set
            }
            
        except Exception as e:
            print(f"Erreur lors du calcul des statistiques: {e}")
            return {'error': 'Erreur lors du calcul des statistiques'}
