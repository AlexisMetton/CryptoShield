# CryptoShield - Test CoinJoin Bitcoin

## Description

CryptoShield est un projet Python pour tester et expérimenter avec CoinJoin sur le testnet Bitcoin. Ce projet permet d'anonymiser vos transactions Bitcoin en utilisant la technique CoinJoin.

## Fonctionnalités

- Interface web moderne pour tester CoinJoin
- Connexion au testnet Bitcoin
- Simulation de transactions CoinJoin
- Analyse de l'anonymisation
- Visualisation des UTXO
- Tests de performance
- **Persistance des données avec PostgreSQL et Prisma**
- **Gestion sécurisée des portefeuilles Bitcoin**

## Installation

1. Cloner le repository :
```bash
git clone <repository-url>
cd CryptoShield
```

2. Créer un environnement virtuel :
```bash
python -m venv venv
source venv/bin/activate  # Sur Windows: venv\Scripts\activate
```

3. Installer les dépendances :
```bash
pip install -r requirements.txt
```

4. Configurer les variables d'environnement :
```bash
cp env_example.txt .env
# Éditer .env avec vos configurations
```

## Configuration de la Base de Données

### Prérequis

- **PostgreSQL** installé et en cours d'exécution
- **Python 3.8+** avec les dépendances installées

### Configuration PostgreSQL

1. **Installer PostgreSQL** (si pas déjà fait) :
   - Windows : Télécharger depuis [postgresql.org](https://www.postgresql.org/download/windows/)
   - Linux : `sudo apt-get install postgresql postgresql-contrib`
   - macOS : `brew install postgresql`

2. **Créer une base de données** :
```bash
# Se connecter à PostgreSQL
psql -U postgres

# Créer la base de données
CREATE DATABASE cryptoshield;
CREATE USER cryptoshield_user WITH PASSWORD 'votre_mot_de_passe';
GRANT ALL PRIVILEGES ON DATABASE cryptoshield TO cryptoshield_user;
\q
```

### Configuration Prisma

1. **Configurer la connexion** dans `.env` :
```env
DATABASE_URL="postgresql://cryptoshield_user:votre_mot_de_passe@localhost:5432/cryptoshield"
```

2. **Initialiser la base de données** :
```bash
# Générer le client Prisma
prisma generate

# Pousser le schéma vers la base de données
prisma db push
```

3. **Vérifier la configuration** :
```bash
python scripts/setup_database.py
```

### Structure de la Base de Données

Le projet utilise Prisma avec les modèles suivants :

- **CoinJoinSession** : Sessions de CoinJoin avec participants et montants
- **Participant** : Participants aux sessions CoinJoin
- **Wallet** : Portefeuilles Bitcoin avec adresses et clés chiffrées
- **Transaction** : Transactions Bitcoin (UTXOs)
- **FaucetRequest** : Demandes de fonds testnet

## Utilisation

1. **Démarrer l'application** :
```bash
python app.py
```

2. **Ouvrir votre navigateur** sur `http://localhost:5000`

3. **Créer votre premier portefeuille** :
   - Aller sur la page "Portefeuille"
   - Créer un nouveau portefeuille avec un mot de passe
   - Générer des adresses Bitcoin testnet

4. **Tester CoinJoin** :
   - Créer une session CoinJoin
   - Ajouter des participants
   - Analyser l'anonymisation

## Structure du Projet

```
CryptoShield/
├── app.py                 # Application Flask principale
├── requirements.txt       # Dépendances Python
├── env_example.txt        # Exemple de configuration
├── .env                   # Configuration (à créer)
├── static/                # Fichiers statiques (CSS, JS)
├── templates/             # Templates HTML
├── crypto/                # Module principal
│   ├── __init__.py
│   ├── coinjoin.py        # Logique CoinJoin persistante
│   ├── wallet.py          # Gestion du portefeuille persistante
│   ├── testnet.py         # Connexion testnet
│   ├── database.py        # Gestion de la base de données
│   └── faucet_helper.py   # Aide pour les faucets
├── prisma/                # Configuration Prisma
│   └── schema.prisma      # Schéma de base de données
├── scripts/               # Scripts utilitaires
│   └── setup_database.py  # Configuration automatique
└── tests/                 # Tests unitaires
    └── test_coinjoin.py
```

## Fonctionnalités Avancées

### Synchronisation des Soldes

Le système synchronise automatiquement les soldes avec les APIs externes :
- **Mempool.space** (prioritaire)
- **BlockCypher** (fallback)
- **Blockstream** (fallback)

### Sécurité des Portefeuilles

- **Chiffrement AES-256** des clés privées
- **Dérivation PBKDF2** pour les mots de passe
- **Stockage sécurisé** en base de données

### APIs Disponibles

- `GET /api/wallet/real-time-balance/<address>` : Solde en temps réel
- `POST /api/wallet/sync-balances` : Synchronisation des soldes
- `POST /api/wallet/generate-address` : Génération d'adresse

## Dépannage

### Erreurs de Connexion Base de Données

```bash
# Vérifier que PostgreSQL tourne
netstat -an | grep 5432

# Tester la connexion
psql -U cryptoshield_user -d cryptoshield -h localhost
```

### Réinitialiser la Base de Données

```bash
# Supprimer et recréer
prisma db push --force-reset
```

### Logs de Débogage

```bash
# Activer les logs Prisma
export DEBUG=prisma:*
python app.py
```

## Contribution

1. Fork le projet
2. Créer une branche feature (`git checkout -b feature/AmazingFeature`)
3. Commit les changements (`git commit -m 'Add AmazingFeature'`)
4. Push vers la branche (`git push origin feature/AmazingFeature`)
5. Ouvrir une Pull Request

## Licence

Ce projet est sous licence MIT. Voir le fichier `LICENSE` pour plus de détails.