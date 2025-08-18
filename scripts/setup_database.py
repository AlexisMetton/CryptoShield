#!/usr/bin/env python3
"""
Script d'initialisation de la base de données CryptoShield
"""

import os
import sys
import subprocess
from pathlib import Path

# Ajouter le répertoire parent au chemin Python pour importer le module crypto
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def run_command(command, description):
    """Exécuter une commande avec gestion d'erreur"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} - Succès")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} - Erreur:")
        print(f"   Commande: {command}")
        print(f"   Erreur: {e.stderr}")
        return False

def check_prisma_installation():
    """Vérifier que Prisma est installé"""
    print("🔍 Vérification de l'installation Prisma...")
    
    try:
        result = subprocess.run("prisma --version", shell=True, capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Prisma installé: {result.stdout.strip()}")
            return True
        else:
            print("❌ Prisma non trouvé")
            return False
    except FileNotFoundError:
        print("❌ Prisma non installé")
        return False

def setup_database():
    """Configurer la base de données"""
    print("🚀 Configuration de la base de données CryptoShield")
    print("=" * 50)
    
    # Vérifier que le fichier .env existe
    if not os.path.exists('.env'):
        print("❌ Fichier .env non trouvé")
        print("   Copiez env_example.txt vers .env et configurez vos variables")
        return False
    
    # Vérifier Prisma
    if not check_prisma_installation():
        print("📦 Installation de Prisma...")
        if not run_command("pip install prisma", "Installation de Prisma"):
            return False
    
    # Générer le client Prisma
    if not run_command("prisma generate", "Génération du client Prisma"):
        return False
    
    # Créer les tables en base de données
    if not run_command("prisma db push", "Création des tables en base de données"):
        return False
    
    # Vérifier la connexion
    print("🔍 Test de connexion à la base de données...")
    try:
        from crypto.database import db_manager
        with db_manager:
            db = db_manager.get_db()
            # Test simple
            session_count = db.coinjoinsession.count()
            print(f"✅ Connexion réussie - {session_count} sessions existantes")
    except Exception as e:
        print(f"❌ Erreur de connexion: {e}")
        return False
    
    print("\n🎉 Configuration terminée avec succès!")
    print("\n📋 Prochaines étapes:")
    print("   1. Redémarrez votre application Flask")
    print("   2. Testez la création d'une session CoinJoin")
    print("   3. Vérifiez que les données sont persistées")
    
    return True

def reset_database():
    """Réinitialiser la base de données (ATTENTION: supprime toutes les données)"""
    print("⚠️  ATTENTION: Cette opération va supprimer toutes les données!")
    response = input("Êtes-vous sûr? (oui/non): ")
    
    if response.lower() != 'oui':
        print("❌ Opération annulée")
        return False
    
    print("🗑️  Réinitialisation de la base de données...")
    
    if not run_command("prisma db push --force-reset", "Réinitialisation de la base de données"):
        return False
    
    print("✅ Base de données réinitialisée")
    return True

def main():
    """Fonction principale"""
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "reset":
            reset_database()
        elif command == "setup":
            setup_database()
        else:
            print("Usage: python setup_database.py [setup|reset]")
    else:
        setup_database()

if __name__ == "__main__":
    main()
