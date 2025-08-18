"""
Module de gestion du portefeuille Bitcoin avec persistance Prisma
"""

import hashlib
import hmac
import secrets
import os
import base58
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from .database import get_db
from .testnet import TestnetConnection

class BitcoinWallet:
    """Portefeuille Bitcoin avec persistance Prisma"""
    
    def __init__(self, wallet_id: Optional[str] = None):
        self.wallet_id = wallet_id
        self.testnet = TestnetConnection()
        self.db = get_db()
        
        if wallet_id:
            self._load_wallet(wallet_id)
        else:
            self.seed = None
            self.master_key = None
        
    def _generate_seed(self) -> str:
        """Générer une seed aléatoire"""
        return secrets.token_hex(32)
    
    def _derive_master_key(self, seed: str) -> bytes:
        """Dériver la clé maître depuis la seed"""
        salt = b'cryptoshield'
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return kdf.derive(seed.encode())
    
    def _encrypt_private_key(self, private_key: bytes, password: str) -> str:
        """Chiffrer une clé privée"""
        # Générer une clé de chiffrement depuis le mot de passe
        salt = os.urandom(16)
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = kdf.derive(password.encode())
        
        # Chiffrer la clé privée
        iv = os.urandom(16)
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
        encryptor = cipher.encryptor()
        
        # Padding PKCS7
        padded_data = private_key + bytes([16 - len(private_key) % 16] * (16 - len(private_key) % 16))
        encrypted_data = encryptor.update(padded_data) + encryptor.finalize()
        
        # Retourner les données chiffrées encodées en base64
        import base64
        return base64.b64encode(salt + iv + encrypted_data).decode()
    
    def _decrypt_private_key(self, encrypted_key: str, password: str) -> bytes:
        """Déchiffrer une clé privée"""
        import base64
        
        # Décoder les données chiffrées
        encrypted_data = base64.b64decode(encrypted_key)
        
        # Extraire salt, IV et données chiffrées
        salt = encrypted_data[:16]
        iv = encrypted_data[16:32]
        ciphertext = encrypted_data[32:]
        
        # Régénérer la clé de chiffrement
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = kdf.derive(password.encode())
        
        # Déchiffrer
        cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
        decryptor = cipher.decryptor()
        decrypted_data = decryptor.update(ciphertext) + decryptor.finalize()
        
        # Retirer le padding
        padding_length = decrypted_data[-1]
        return decrypted_data[:-padding_length]
    
    def create_wallet(self, password: str) -> str:
        """Créer un nouveau wallet avec persistance"""
        try:
            # Générer la seed et la clé maître
            seed = self._generate_seed()
            master_key = self._derive_master_key(seed)
            
            # Générer la première adresse
            first_address = self._generate_address_from_key(master_key, 0)
            
            # Chiffrer la seed
            encrypted_seed = self._encrypt_private_key(seed.encode(), password)
            
            # Créer le wallet en base de données
            wallet = self.db.wallet.create({
                'address': first_address,
                'privateKey': encrypted_seed,
                'balance': 0.0,
                'isTestnet': True
            })
            
            self.wallet_id = wallet.id
            self.seed = seed
            self.master_key = master_key
            
            return wallet.id
            
        except Exception as e:
            print(f"Erreur lors de la création du wallet: {e}")
            raise
    
    def _load_wallet(self, wallet_id: str):
        """Charger un wallet existant"""
        try:
            wallet = self.db.wallet.find_unique(where={'id': wallet_id})
            if not wallet:
                raise ValueError(f"Wallet {wallet_id} non trouvé")
            
            self.wallet_id = wallet.id
            # Note: La seed n'est pas chargée automatiquement pour des raisons de sécurité
            # Elle doit être déchiffrée explicitement avec le mot de passe
            
        except Exception as e:
            print(f"Erreur lors du chargement du wallet: {e}")
            raise
    
    def unlock_wallet(self, password: str) -> bool:
        """Déverrouiller le wallet avec le mot de passe"""
        try:
            wallet = self.db.wallet.find_unique(where={'id': self.wallet_id})
            if not wallet:
                return False
            
            # Déchiffrer la seed
            encrypted_seed = wallet.privateKey
            seed_bytes = self._decrypt_private_key(encrypted_seed, password)
            self.seed = seed_bytes.decode()
            self.master_key = self._derive_master_key(self.seed)
            
            return True
            
        except Exception as e:
            print(f"Erreur lors du déverrouillage: {e}")
            return False
    
    def generate_address(self, index: int = 0) -> str:
        """Générer une nouvelle adresse Bitcoin testnet"""
        if not self.master_key:
            raise ValueError("Wallet non déverrouillé. Appelez unlock_wallet() d'abord.")
        
        address = self._generate_address_from_key(self.master_key, index)
        
        # Vérifier si l'adresse existe déjà en base
        existing_wallet = self.db.wallet.find_first(where={'address': address})
        if not existing_wallet:
            # Créer un nouveau wallet pour cette adresse
            encrypted_seed = self._encrypt_private_key(self.seed.encode(), "default_password")
            self.db.wallet.create({
                'address': address,
                'privateKey': encrypted_seed,
                'balance': 0.0,
                'isTestnet': True
            })
        
        return address
    
    def _generate_address_from_key(self, master_key: bytes, index: int) -> str:
        """Générer une adresse depuis une clé maître et un index"""
        # Version testnet pour P2PKH
        version = b'\x6f'
        
        # Dériver la clé privée pour cet index
        private_key = self._derive_child_key(master_key, index)
        
        # Obtenir la clé publique
        public_key = self._private_to_public(private_key)
        
        # Hasher la clé publique
        ripemd160_hash = self._ripemd160_sha256(public_key)
        
        # Ajouter la version
        versioned_payload = version + ripemd160_hash
        
        # Calculer le checksum
        checksum = self._double_sha256(versioned_payload)[:4]
        
        # Construire l'adresse finale
        address_bytes = versioned_payload + checksum
        return base58.b58encode(address_bytes).decode()
    
    def _derive_child_key(self, master_key: bytes, index: int) -> bytes:
        """Dériver une clé enfant pour un index donné"""
        data = master_key + index.to_bytes(4, 'big')
        return hashlib.sha256(data).digest()
    
    def _private_to_public(self, private_key: bytes) -> bytes:
        """Convertir une clé privée en clé publique (simplifié)"""
        return hashlib.sha256(private_key).digest()
    
    def _ripemd160_sha256(self, data: bytes) -> bytes:
        """Calculer RIPEMD160(SHA256(data))"""
        sha256_hash = hashlib.sha256(data).digest()
        return hashlib.sha256(sha256_hash).digest()[:20]
    
    def _double_sha256(self, data: bytes) -> bytes:
        """Calculer SHA256(SHA256(data))"""
        first_hash = hashlib.sha256(data).digest()
        return hashlib.sha256(first_hash).digest()
    
    def get_balance(self, address: Optional[str] = None, sync: bool = True) -> float:
        """Obtenir le solde d'une adresse ou du wallet entier"""
        try:           
            if address:
                # Solde d'une adresse spécifique
                wallet = self.db.wallet.find_unique(where={'address': address})
                if wallet:
                    return wallet.balance
                return 0.0
            else:
                # Solde total de tous les wallets
                wallets = self.db.wallet.find_many(where={'isTestnet': True})
                return sum(wallet.balance for wallet in wallets)
                
        except Exception as e:
            print(f"Erreur lors de la récupération du solde: {e}")
            return 0.0
    
    def update_balance(self, address: str, new_balance: float):
        """Mettre à jour le solde d'une adresse"""
        try:
            self.db.wallet.update(
                where={'address': address},
                data={
                    'balance': new_balance,
                    'updatedAt': datetime.now()
                }
            )
        except Exception as e:
            print(f"Erreur lors de la mise à jour du solde: {e}")
    
    def get_all_addresses(self) -> List[Dict]:
        """Obtenir toutes les adresses du wallet"""
        try:
            wallets = self.db.wallet.find_many(
                where={'isTestnet': True}
            )
            
            return [
                {
                    'id': wallet.id,
                    'address': wallet.address,
                    'balance': wallet.balance,
                    'created_at': wallet.createdAt.isoformat(),
                    'updated_at': wallet.updatedAt.isoformat()
                } for wallet in wallets
            ]
            
        except Exception as e:
            print(f"Erreur lors de la récupération des adresses: {e}")
            return []
    
    def add_transaction(self, tx_hash: str, amount: float, from_address: str, to_address: str, status: str = 'PENDING'):
        """Ajouter une transaction au wallet"""
        try:
            # Créer l'enregistrement de transaction
            transaction = self.db.transaction.create({
                'hash': tx_hash,
                'amount': amount,
                'fromAddress': from_address,
                'toAddress': to_address,
                'status': status,
                'confirmations': 0,
                'walletId': self.wallet_id
            })
            
            # Mettre à jour les soldes si nécessaire
            if status == 'CONFIRMED':
                # Mettre à jour le solde de l'adresse de destination
                self._update_address_balance(to_address, amount)
                
                # Décrémenter le solde de l'adresse d'origine
                if from_address != 'coinjoin_input':  # Pas pour les CoinJoin
                    self._update_address_balance(from_address, -amount)
            
            return transaction.id
            
        except Exception as e:
            print(f"Erreur lors de l'ajout de la transaction: {e}")
            return None
    
    def _update_address_balance(self, address: str, amount_change: float):
        """Mettre à jour le solde d'une adresse"""
        try:
            wallet = self.db.wallet.find_unique(where={'address': address})
            if wallet:
                new_balance = wallet.balance + amount_change
                self.db.wallet.update(
                    where={'id': wallet.id},
                    data={
                        'balance': max(0, new_balance),  # Éviter les soldes négatifs
                        'updatedAt': datetime.now()
                    }
                )
        except Exception as e:
            print(f"Erreur lors de la mise à jour du solde: {e}")
    
    def get_transactions(self, address: Optional[str] = None) -> List[Dict]:
        """Obtenir les transactions d'une adresse ou du wallet entier"""
        try:
            if address:
                # Transactions d'une adresse spécifique
                transactions = self.db.transaction.find_many(
                    where={
                        'OR': [
                            {'fromAddress': address},
                            {'toAddress': address}
                        ]
                    }
                )
            else:
                # Toutes les transactions du wallet
                transactions = self.db.transaction.find_many(
                    where={'walletId': self.wallet_id}
                )
            
            return [
                {
                    'id': tx.id,
                    'hash': tx.hash,
                    'amount': tx.amount,
                    'from_address': tx.fromAddress,
                    'to_address': tx.toAddress,
                    'status': tx.status,
                    'confirmations': tx.confirmations,
                    'created_at': tx.createdAt.isoformat()
                } for tx in transactions
            ]
            
        except Exception as e:
            print(f"Erreur lors de la récupération des transactions: {e}")
            return []
    
    def sync_balances(self):
        """Synchroniser les soldes avec le testnet"""
        try:
            wallets = self.db.wallet.find_many(where={'isTestnet': True})
            
            for wallet in wallets:
                # Récupérer le solde depuis le testnet
                balance = self.testnet.get_balance(wallet.address)
                
                # Mettre à jour en base si différent
                if abs(balance - wallet.balance) > 0.000001:  # Tolérance
                    self.db.wallet.update(
                        where={'id': wallet.id},
                        data={
                            'balance': balance,
                            'updatedAt': datetime.now()
                        }
                    )
                    print(f"Solde mis à jour pour {wallet.address}: {wallet.balance} -> {balance}")
                    
        except Exception as e:
            print(f"Erreur lors de la synchronisation: {e}")
    
    def get_real_time_balance(self, address: Optional[str] = None) -> float:
        """Obtenir le solde en temps réel depuis les APIs externes (sans sauvegarder)"""
        try:
            if address:
                # Solde d'une adresse spécifique depuis l'API
                return self.testnet.get_balance(address)
            else:
                # Solde total de toutes les adresses depuis les APIs
                wallets = self.db.wallet.find_many(where={'isTestnet': True})
                total_balance = 0.0
                for wallet in wallets:
                    total_balance += self.testnet.get_balance(wallet.address)
                return total_balance
                
        except Exception as e:
            print(f"Erreur lors de la récupération du solde temps réel: {e}")
            return 0.0
    
    def export_wallet_data(self) -> Dict:
        """Exporter les données du wallet (sans les clés privées)"""
        try:
            wallets = self.db.wallet.find_many(where={'isTestnet': True})
            transactions = self.db.transaction.find_many(
                where={'walletId': self.wallet_id}
            )
            
            return {
                'wallets': [
                    {
                        'address': wallet.address,
                        'balance': wallet.balance,
                        'created_at': wallet.createdAt.isoformat(),
                        'updated_at': wallet.updatedAt.isoformat()
                    } for wallet in wallets
                ],
                'transactions': [
                    {
                        'hash': tx.hash,
                        'amount': tx.amount,
                        'from_address': tx.fromAddress,
                        'to_address': tx.toAddress,
                        'status': tx.status,
                        'created_at': tx.createdAt.isoformat()
                    } for tx in transactions
                ],
                'total_balance': sum(wallet.balance for wallet in wallets),
                'total_transactions': len(transactions)
            }
            
        except Exception as e:
            print(f"Erreur lors de l'export: {e}")
            return {}
    
    def delete_wallet(self, wallet_id: str) -> bool:
        """Supprimer un wallet (ATTENTION: irréversible)"""
        try:
            # Supprimer les transactions associées
            self.db.transaction.delete_many(where={'walletId': wallet_id})
            
            # Supprimer le wallet
            self.db.wallet.delete(where={'id': wallet_id})
            
            return True
            
        except Exception as e:
            print(f"Erreur lors de la suppression: {e}")
            return False
    
    # Méthodes de compatibilité avec l'ancienne API
    def add_utxo(self, txid: str, vout: int, value: float, address: str):
        """Ajouter un UTXO au portefeuille (compatibilité)"""
        # Créer une transaction pour représenter l'UTXO
        self.add_transaction(
            tx_hash=f"{txid}:{vout}",
            amount=value,
            from_address="coinjoin_input",
            to_address=address,
            status="CONFIRMED"
        )
    
    def get_available_utxos(self, min_value: float = 0.0) -> List[Dict]:
        """Obtenir les UTXO disponibles (compatibilité)"""
        transactions = self.get_transactions()
        utxos = []
        for tx in transactions:
            if tx['status'] == 'CONFIRMED' and tx['amount'] >= min_value:
                utxos.append({
                    'txid': tx['hash'].split(':')[0] if ':' in tx['hash'] else tx['hash'],
                    'vout': int(tx['hash'].split(':')[1]) if ':' in tx['hash'] else 0,
                    'value': tx['amount'],
                    'address': tx['to_address'],
                    'spent': False
                })
        return utxos
    
    def mark_utxo_spent(self, txid: str, vout: int):
        """Marquer un UTXO comme dépensé (compatibilité)"""
        # Mettre à jour le statut de la transaction
        try:
            self.db.transaction.update_many(
                where={
                    'hash': f"{txid}:{vout}",
                    'walletId': self.wallet_id
                },
                data={'status': 'SPENT'}
            )
        except Exception as e:
            print(f"Erreur lors du marquage UTXO: {e}")
    
    def export_wallet(self) -> Dict:
        """Exporter les données du portefeuille (compatibilité)"""
        return self.export_wallet_data()
    
    def import_wallet(self, data: Dict):
        """Importer les données du portefeuille (compatibilité)"""
        # Cette méthode est maintenant obsolète car les données sont en base
        print("Import non supporté avec la persistance. Utilisez create_wallet() et unlock_wallet().")
    
    def save_wallet(self, filename: str):
        """Sauvegarder le portefeuille dans un fichier (compatibilité)"""
        import json
        wallet_data = self.export_wallet_data()
        with open(filename, 'w') as f:
            json.dump(wallet_data, f, indent=2)
    
    def load_wallet(self, filename: str):
        """Charger le portefeuille depuis un fichier (compatibilité)"""
        # Cette méthode est maintenant obsolète car les données sont en base
        print("Load non supporté avec la persistance. Utilisez BitcoinWallet(wallet_id).")
