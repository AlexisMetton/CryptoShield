"""
Module de connexion au testnet Bitcoin
"""

import requests
import json
import os
from typing import Dict, List, Optional
from dotenv import load_dotenv

load_dotenv()

class TestnetConnection:
    """Gestionnaire de connexion au testnet Bitcoin"""
    
    def __init__(self):
        self.testnet = os.getenv('BITCOIN_TESTNET', 'True').lower() == 'true'
        self.rpc_host = os.getenv('BITCOIN_RPC_HOST', 'localhost')
        self.rpc_port = int(os.getenv('BITCOIN_RPC_PORT', '18332'))
        self.rpc_user = os.getenv('BITCOIN_RPC_USER', '')
        self.rpc_password = os.getenv('BITCOIN_RPC_PASSWORD', '')
        
        # URLs pour les APIs publiques (fallback)
        self.blockchain_info_url = "https://testnet.blockchain.info"
        self.blockcypher_url = "https://api.blockcypher.com/v1/btc/test3"
        
    def get_balance(self, address: str) -> float:
        """Obtenir le solde d'une adresse sur le testnet"""
        try:
            # Essayer d'abord avec l'API publique
            url = f"{self.blockchain_info_url}/rawaddr/{address}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return data.get('final_balance', 0) / 100000000  # Convertir satoshis en BTC
            else:
                # Fallback vers BlockCypher
                url = f"{self.blockcypher_url}/addrs/{address}/balance"
                response = requests.get(url, timeout=10)
                
                if response.status_code == 200:
                    data = response.json()
                    return data.get('final_balance', 0) / 100000000
                    
        except Exception as e:
            print(f"Erreur lors de la récupération du solde: {e}")
            
        return 0.0
    
    def get_transactions(self, address: str) -> List[Dict]:
        """Obtenir les transactions d'une adresse"""
        try:
            url = f"{self.blockchain_info_url}/rawaddr/{address}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return data.get('txs', [])
                
        except Exception as e:
            print(f"Erreur lors de la récupération des transactions: {e}")
            
        return []
    
    def broadcast_transaction(self, tx_hex: str) -> Optional[str]:
        """Diffuser une transaction sur le testnet"""
        try:
            url = f"{self.blockcypher_url}/txs/push"
            payload = {"tx": tx_hex}
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return data.get('tx', {}).get('hash')
            else:
                print(f"Erreur lors de la diffusion: {response.text}")
                
        except Exception as e:
            print(f"Erreur lors de la diffusion de la transaction: {e}")
            
        return None
    
    def get_testnet_faucet(self) -> str:
        """Obtenir des fonds de test depuis un faucet"""
        faucets = [
            "https://testnet-faucet.mempool.co/",
            "https://coinfaucet.eu/en/btc-testnet/",
            "https://testnet.help/"
        ]
        
        return "Utilisez un de ces faucets pour obtenir des fonds de test:\n" + "\n".join(faucets)
    
    def is_testnet_address(self, address: str) -> bool:
        """Vérifier si une adresse est une adresse testnet"""
        # Les adresses testnet commencent généralement par 'm', 'n', '2' ou 'tb1'
        return address.startswith(('m', 'n', '2', 'tb1'))
