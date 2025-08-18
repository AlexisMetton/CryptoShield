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
        
        # URLs pour les APIs publiques (mise à jour)
        self.blockcypher_url = "https://api.blockcypher.com/v1/btc/test3"
        self.mempool_url = "https://mempool.space/testnet/api"
        self.blockstream_url = "https://blockstream.info/testnet/api"
        
    def get_balance(self, address: str) -> float:
        """Obtenir le solde d'une adresse sur le testnet"""
        try:
            # Utiliser Mempool.space comme API principale (plus fiable pour le testnet)
            url = f"{self.mempool_url}/address/{address}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                # Calculer le solde total (confirmé + en attente)
                confirmed_balance = data.get('chain_stats', {}).get('funded_txo_sum', 0) - data.get('chain_stats', {}).get('spent_txo_sum', 0)
                mempool_balance = data.get('mempool_stats', {}).get('funded_txo_sum', 0) - data.get('mempool_stats', {}).get('spent_txo_sum', 0)
                total_balance = (confirmed_balance + mempool_balance) / 100000000  # Convertir satoshis en BTC
                return total_balance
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
            # Utiliser Mempool.space comme API principale
            url = f"{self.mempool_url}/address/{address}/txs"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                return response.json()
            else:
                # Fallback vers BlockCypher
                url = f"{self.blockcypher_url}/addrs/{address}/full"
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
            # Essayer d'abord BlockCypher
            url = f"{self.blockcypher_url}/txs/push"
            payload = {"tx": tx_hex}
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                return data.get('tx', {}).get('hash')
            else:
                # Fallback vers Mempool.space
                url = f"{self.mempool_url}/tx"
                response = requests.post(url, data=tx_hex, headers={'Content-Type': 'text/plain'}, timeout=10)
                
                if response.status_code == 200:
                    return response.text.strip()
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
            "https://testnet.help/",
            "https://faucet.bitcoincloud.net/"
        ]
        
        return "Utilisez un de ces faucets pour obtenir des fonds de test:\n" + "\n".join(faucets)
    
    def is_testnet_address(self, address: str) -> bool:
        """Vérifier si une adresse est une adresse testnet"""
        # Les adresses testnet commencent généralement par 'm', 'n', '2' ou 'tb1'
        return address.startswith(('m', 'n', '2', 'tb1'))
