# incident-tracker-devsecops

Application web qui permet de signaler des incidents de sécurité et de les
suivre jusqu'à leur résolution, par exemple après une alerte du SIEM.

> Projet en cours : le cadrage est terminé, le développement commence.

## Objectif

Intégrer la sécurité à chaque étape du développement, et pas seulement à la
fin : à chaque modification, un pipeline analyse le code, les dépendances,
les secrets et l'image Docker, puis teste l'application en marche.

## Fonctionnalités prévues

- Se connecter, en tant que demandeur ou analyste
- Créer un ticket d'incident
- Voir la liste des tickets
- Ouvrir un ticket
- Changer le statut d'un ticket (analyste uniquement)

## Choix techniques

| Élément | Choix | Raison |
|---|---|---|
| Application | Python / Flask | Léger, et bien couvert par les outils d'analyse |
| Base de données | PostgreSQL | Utilisé en entreprise, et m'oblige à gérer un vrai secret |
| Conteneurs | Docker | Même environnement en local et dans le pipeline |
| CI | GitHub Actions | Intégré à GitHub, où se trouve le code |

## Contrôles de sécurité prévus

| Contrôle | Outil |
|---|---|
| Analyse du code | Semgrep |
| Dépendances et image Docker | Trivy |
| Recherche de secrets | Gitleaks |
| Test de l'application en marche | OWASP ZAP |
| Droits d'accès aux tickets | Tests écrits à la main |

## Cadrage

Données du ticket, droits et risques : [docs/cadrage.md](docs/cadrage.md)

## Avancement

- [x] Cadrage
- [ ] Application Flask
- [ ] Docker
- [ ] Pipeline de sécurité
- [ ] Déploiement

## Auteure

Fatoumata Binta Diallo, élève-ingénieure en Sécurité des Technologies
Informatiques à l'INSA Centre Val de Loire
