"""
Module d'aide pour obtenir des bitcoins de test via les faucets
"""

import requests
import time
import json
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

@dataclass
class FaucetInfo:
    """Informations sur un faucet"""
    name: str
    url: str
    description: str
    amount: float
    delay: int  # Délai en secondes
    requires_captcha: bool
    status: str = "unknown"

class FaucetHelper:
    """Classe pour gérer l'obtention de bitcoins de test"""
    
    def __init__(self):
        self.faucets = self._initialize_faucets()
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'CryptoShield/1.0 (Testnet Faucet Helper)'
        })
    
    def _initialize_faucets(self) -> List[FaucetInfo]:
        """Initialiser la liste des faucets disponibles"""
        return [
            FaucetInfo(
                name="Mempool Faucet",
                url="https://testnet-faucet.mempool.co/",
                description="Faucet rapide et fiable, pas de captcha",
                amount=0.01,
                delay=120,
                requires_captcha=False
            ),
            FaucetInfo(
                name="CoinFaucet",
                url="https://coinfaucet.eu/en/btc-testnet/",
                description="Interface simple avec captcha",
                amount=0.001,
                delay=60,
                requires_captcha=True
            ),
            FaucetInfo(
                name="Testnet.help",
                url="https://testnet.help/",
                description="Ressources éducatives et faucet",
                amount=0.005,
                delay=180,
                requires_captcha=False
            )
        ]
    
    def get_available_faucets(self) -> List[Dict]:
        """Obtenir la liste des faucets disponibles"""
        return [
            {
                'name': faucet.name,
                'url': faucet.url,
                'description': faucet.description,
                'amount': faucet.amount,
                'delay': faucet.delay,
                'requires_captcha': faucet.requires_captcha,
                'status': faucet.status
            }
            for faucet in self.faucets
        ]
    
    def check_faucet_status(self, faucet_name: str) -> str:
        """Vérifier le statut d'un faucet"""
        try:
            faucet = next((f for f in self.faucets if f.name == faucet_name), None)
            if not faucet:
                return "unknown"
            
            response = self.session.get(faucet.url, timeout=10)
            if response.status_code == 200:
                faucet.status = "online"
                return "online"
            else:
                faucet.status = "offline"
                return "offline"
        except Exception:
            faucet.status = "offline"
            return "offline"
    
    def request_funds_mempool(self, address: str) -> Dict:
        """Demander des fonds via Mempool Faucet"""
        try:
            # Mempool faucet utilise une API simple
            api_url = "https://testnet-faucet.mempool.co/api/faucet"
            data = {
                "address": address,
                "amount": 0.01
            }
            
            response = self.session.post(api_url, json=data, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                return {
                    'success': True,
                    'message': f"Demande envoyée avec succès. Vous recevrez 0.01 BTC dans ~2 minutes.",
                    'tx_hash': result.get('txid'),
                    'amount': 0.01
                }
            else:
                return {
                    'success': False,
                    'message': f"Erreur: {response.status_code} - {response.text}",
                    'tx_hash': None,
                    'amount': 0
                }
                
        except Exception as e:
            return {
                'success': False,
                'message': f"Erreur de connexion: {str(e)}",
                'tx_hash': None,
                'amount': 0
            }
    
    def request_funds_coinfaucet(self, address: str) -> Dict:
        """Demander des fonds via CoinFaucet"""
        try:
            # CoinFaucet nécessite une requête POST avec captcha
            # Pour simplifier, on retourne les instructions
            return {
                'success': True,
                'message': f"Veuillez visiter {self.faucets[1].url} et entrer l'adresse {address} manuellement.",
                'instructions': [
                    "1. Allez sur https://coinfaucet.eu/en/btc-testnet/",
                    "2. Collez votre adresse testnet",
                    "3. Résolvez le captcha",
                    "4. Cliquez sur 'Get Bitcoins'",
                    "5. Attendez 1-2 minutes"
                ],
                'amount': 0.001
            }
        except Exception as e:
            return {
                'success': False,
                'message': f"Erreur: {str(e)}",
                'amount': 0
            }
    
    def request_funds(self, address: str, faucet_name: str = "Mempool Faucet") -> Dict:
        """Demander des fonds via un faucet spécifique"""
        
        # Vérifier que l'adresse est valide
        if not self._is_valid_testnet_address(address):
            return {
                'success': False,
                'message': "Adresse testnet invalide. Assurez-vous qu'elle commence par 'm', 'n', '2' ou 'tb1'.",
                'amount': 0
            }
        
        # Sélectionner le faucet
        if faucet_name == "Mempool Faucet":
            return self.request_funds_mempool(address)
        elif faucet_name == "CoinFaucet":
            return self.request_funds_coinfaucet(address)
        else:
            return {
                'success': False,
                'message': f"Faucet '{faucet_name}' non supporté.",
                'amount': 0
            }
    
    def _is_valid_testnet_address(self, address: str) -> bool:
        """Vérifier si une adresse est une adresse testnet valide"""
        if not address:
            return False
        
        # Adresses testnet commencent par m, n, 2, ou tb1
        valid_prefixes = ['m', 'n', '2', 'tb1']
        return any(address.startswith(prefix) for prefix in valid_prefixes)
    
    def get_balance(self, address: str) -> Dict:
        """Vérifier le solde d'une adresse testnet"""
        try:
            # Utiliser l'API BlockCypher pour vérifier le solde
            url = f"https://live.blockcypher.com/btc-testnet/addrs/{address}/balance/"
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                balance_btc = data.get('final_balance', 0) / 100000000  # Convertir satoshis en BTC
                
                return {
                    'success': True,
                    'balance': balance_btc,
                    'balance_satoshis': data.get('final_balance', 0),
                    'total_received': data.get('total_received', 0) / 100000000,
                    'total_sent': data.get('total_sent', 0) / 100000000,
                    'tx_count': data.get('n_tx', 0)
                }
            else:
                return {
                    'success': False,
                    'message': f"Erreur API: {response.status_code}",
                    'balance': 0
                }
                
        except Exception as e:
            return {
                'success': False,
                'message': f"Erreur de connexion: {str(e)}",
                'balance': 0
            }
    
    def get_explorer_links(self, address: str) -> List[Dict]:
        """Obtenir les liens vers les explorateurs de blocs"""
        return [
            {
                'name': 'Blockchain.info',
                'url': f'https://testnet.blockchain.info/address/{address}',
                'description': 'Interface simple'
            },
            {
                'name': 'BlockCypher',
                'url': f'https://live.blockcypher.com/btc-testnet/address/{address}/',
                'description': 'API disponible'
            },
            {
                'name': 'Smartbit',
                'url': f'https://testnet.smartbit.com.au/address/{address}',
                'description': 'Interface moderne'
            }
        ]
    
    def get_quick_start_guide(self) -> Dict:
        """Obtenir le guide de démarrage rapide"""
        return {
            'title': 'Guide de démarrage rapide',
            'steps': [
                {
                    'step': 1,
                    'title': 'Générer une adresse',
                    'description': 'Dans CryptoShield, allez dans "Portefeuille" et générez une nouvelle adresse testnet.',
                    'action': 'generate_address'
                },
                {
                    'step': 2,
                    'title': 'Obtenir des fonds',
                    'description': 'Utilisez un faucet pour obtenir des bitcoins de test gratuits.',
                    'action': 'request_funds'
                },
                {
                    'step': 3,
                    'title': 'Vérifier le solde',
                    'description': 'Attendez 1-2 minutes puis vérifiez que les fonds sont reçus.',
                    'action': 'check_balance'
                },
                {
                    'step': 4,
                    'title': 'Créer une session CoinJoin',
                    'description': 'Retournez dans CryptoShield et créez votre première session CoinJoin.',
                    'action': 'create_session'
                }
            ],
            'tips': [
                'Commencez avec de petits montants (0.001 BTC)',
                'Les fonds de test sont gratuits et sans valeur',
                'Attendez toujours la confirmation des transactions',
                'Sauvegardez vos adresses importantes'
            ]
        }
    
    def get_troubleshooting_guide(self) -> Dict:
        """Obtenir le guide de résolution de problèmes"""
        return {
            'title': 'Résolution de problèmes',
            'problems': [
                {
                    'problem': 'Adresse invalide',
                    'solutions': [
                        'Vérifiez que l\'adresse commence par m, n, 2 ou tb1',
                        'Assurez-vous qu\'il n\'y a pas d\'espaces',
                        'Utilisez une adresse testnet, pas mainnet'
                    ]
                },
                {
                    'problem': 'Faucet ne fonctionne pas',
                    'solutions': [
                        'Essayez un autre faucet',
                        'Attendez quelques minutes',
                        'Vérifiez votre connexion internet',
                        'Désactivez temporairement votre VPN'
                    ]
                },
                {
                    'problem': 'Solde ne s\'affiche pas',
                    'solutions': [
                        'Attendez 5-10 minutes après réception',
                        'Rafraîchissez la page',
                        'Vérifiez sur un explorateur de blocs',
                        'Générez une nouvelle adresse'
                    ]
                }
            ]
        }
