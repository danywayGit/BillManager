# Family Bill Manager

Une application ultra-légère pour gérer les comptes entre membres d'un foyer, basée sur les revenus de chacun.

## Fonctionnalités
- Gestion des profils avec salaires annuels.
- Calcul automatique des ratios de contribution (prorata des revenus).
- Saisie des factures (Communes ou Individuelles).
- Rapport complet : qui a payé combien, qui doit combien à qui.
- Sauvegarde automatique par mois (ex: `2026-02.json`).

## Comment lancer

### Installation
```bash
# Créer un environnement virtuel
python -m venv .venv

# Activer l'environnement virtuel
# Windows :
.venv\Scripts\activate
# macOS / Linux :
source .venv/bin/activate

# Installer les dépendances
pip install -r requirements.txt
```

### Lancement
```bash
python main.py
```

## Utilisation
1. **Sélection du Mois** : En haut de la fenêtre, choisissez le mois et l'année, puis cliquez sur "Charger / Créer Mois". Cela vous permet de gérer les factures mois par mois.
2. **Onglet Profils** : Ajoutez chaque personne du foyer et son salaire net annuel.
   - Vous pouvez **Modifier** ou **Supprimer** un profil en le sélectionnant dans la liste.
3. **Onglet Factures** : Ajoutez vos dépenses au fur et à mesure.
   - Si c'est une dépense pour toute la maison, choisissez "Commune".
   - Si c'est une dépense personnelle payée par quelqu'un d'autre (ou à suivre), choisissez "Individuelle" et précisez pour qui.
   - Vous pouvez **Modifier** (pour corriger une erreur) ou **Supprimer** une facture en la sélectionnant.
4. **Onglet Bilan** : Cliquez sur "Générer / Actualiser".
   - Vous verrez le tableau des dettes croisées pour faire vos virements d'équilibre.
