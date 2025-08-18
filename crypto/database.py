"""
Gestionnaire de base de données avec Prisma
"""

import os
from typing import Optional
from prisma import Prisma
from dotenv import load_dotenv

load_dotenv()

class DatabaseManager:
    """Gestionnaire centralisé de la base de données"""
    
    def __init__(self):
        self.db: Optional[Prisma] = None
        
    def connect(self):
        """Établir la connexion à la base de données"""
        if self.db is None:
            self.db = Prisma()
            self.db.connect()
            
    def disconnect(self):
        """Fermer la connexion à la base de données"""
        if self.db:
            self.db.disconnect()
            self.db = None
            
    def get_db(self) -> Prisma:
        """Obtenir l'instance de la base de données"""
        if self.db is None:
            self.connect()
        return self.db
        
    def __enter__(self):
        """Context manager pour la connexion"""
        self.connect()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager pour la déconnexion"""
        self.disconnect()

# Instance globale du gestionnaire de base de données
db_manager = DatabaseManager()

def get_db() -> Prisma:
    """Fonction utilitaire pour obtenir la base de données"""
    return db_manager.get_db()
