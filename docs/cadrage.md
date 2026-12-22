# Cadrage

## 1. Données du ticket

- **Identification et suivi** : numéro unique, date de création, demandeur,
  intervenant, statut (émis / en cours / résolu / faux positif)
- **Description** : objet, catégorie, détails, date et heure de l'incident,
  IP de la machine touchée, origine de l'alerte
- **Priorisation** : impact, urgence, priorité calculée à partir des deux
- **Clôture** : notes internes, résolution

Plus tard : pièces jointes, journal des échanges.

## 2. Actions et droits

| Action | Demandeur | Analyste |
|---|---|---|
| Se connecter | oui | oui |
| Créer un ticket | oui | oui |
| Voir la liste | non | oui |
| Ouvrir un ticket | non | oui |
| Changer le statut | non | oui |

## 3. Risques

| Action | Ce qu'un attaquant pourrait tenter | Attaque |
|---|---|---|
| Se connecter | Essayer des milliers de mots de passe | Force brute |
| Créer un ticket | Glisser du JavaScript dans les détails, exécuté chez l'analyste | XSS stockée |
| Voir la liste | Taper du SQL dans un champ de recherche | Injection SQL |
| Ouvrir un ticket | Changer le numéro dans l'URL pour lire un autre ticket | IDOR |
| Changer le statut | Envoyer la requête sans passer par le bouton | Contrôle d'accès défaillant |
