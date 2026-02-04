# 🗂️ Code Classifier Sherbrooke Informatique

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**Scripts Python pour la classification automatique de fichiers et la détection de doublons**

PhD Research Tools - Dominique S. Loyer | UQAM

---

## 📋 Overview

Suite d'outils Python développés pour:
- **Détection de doublons**: Identification intelligente des fichiers en double via hashing SHA-256
- **Classification automatique**: Tri des fichiers par catégories (cours UQAM, projets, etc.)
- **Classification IA**: Intégration avec l'API Gemini pour classifier les fichiers non reconnus
- **Mode interactif**: Validation manuelle et renommage intelligent des fichiers

---

## 🚀 Quick Start

### Installation

```bash
# Cloner le repository
git clone https://github.com/DominiqueLoyer/code-classifier-Sherbrooke-Informatique.git
cd code-classifier-Sherbrooke-Informatique

# Pas de dépendances externes requises (Python standard)
python classifier.py
```

### Utilisation

```bash
# Lancer le classificateur interactif
python classifier.py

# Suivre les instructions:
# 1. Glisser-déposer le dossier à analyser
# 2. Valider les doublons détectés
# 3. Confirmer ou modifier les classifications
```

---

## 📁 Project Structure

```
code-classifier-Sherbrooke-Informatique/
├── README.md                    # Ce fichier
├── classifier.py                # ⭐ Script principal (classification + doublons)
├── classifier_bureau_1206.py    # Version Bureau (optimisée Desktop)
├── dc706.py                     # Duplicate Check v7
├── organisateur.py              # Organisateur de fichiers
├── organiser_1106.py            # Organisateur v11/06
├── organizer.py                 # Organisateur anglais
└── sysTradfr_en.py              # Traducteur système FR-EN
```

---

## 🔧 Catégories de Classification

Le script reconnaît automatiquement les catégories suivantes:

| Catégorie | Mots-clés |
|-----------|-----------|
| DIC9001 | fondements, tendances |
| DIC9050 | séminaire |
| DIC9270 | séminaire |
| DIC9335 | science du web |
| DIC9345 | taln, langage naturel |
| DIC9251 | modélisation |
| DIC9401 | examen général |
| UQAM | uqam |
| Autres | (défaut) |

---

## 📊 Fonctionnalités

### 1. Recherche de Doublons
- Calcul de hash SHA-256 pour identification précise
- Protection des fichiers du Bureau (Desktop)
- Suggestion du nom le plus lisible

### 2. Classification Automatique
- Analyse locale par mots-clés
- Fallback vers API Gemini pour les fichiers non reconnus
- Validation manuelle interactive

### 3. Exécution du Classement
- Création automatique des dossiers de destination
- Copie sécurisée avec gestion des conflits

---

## 🏷️ Citation

```bibtex
@software{loyer2025classifier,
  author = {Loyer, Dominique S.},
  title = {Code Classifier: Automatic File Classification Tools},
  year = {2025},
  publisher = {GitHub},
  url = {https://github.com/DominiqueLoyer/code-classifier-Sherbrooke-Informatique}
}
```

---

## 📜 License

MIT License - See [LICENSE](LICENSE) for details.
