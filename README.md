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
cp .env.example .env
# Éditer .env avec vos configurations
```

## Utilisation

1. Lancer l'application :
```bash
python app.py
```

2. Ouvrir votre navigateur sur `http://localhost:5000`

## Structure du Projet

```
CryptoShield/
├── app.py                 # Application Flask principale
├── requirements.txt       # Dépendances Python
├── .env.example          # Exemple de configuration
├── static/               # Fichiers statiques (CSS, JS)
├── templates/            # Templates HTML
├── crypto/               # Module CoinJoin
│   ├── __init__.py
│   ├── coinjoin.py       # Logique CoinJoin
│   ├── wallet.py         # Gestion du portefeuille
│   └── testnet.py        # Connexion testnet
└── tests/                # Tests unitaires
    └── test_coinjoin.py
```

## Licence

MIT License
