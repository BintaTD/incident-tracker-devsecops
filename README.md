# incident-tracker-devsecops

[![Pipeline](https://github.com/BintaTD/incident-tracker-devsecops/actions/workflows/pipeline.yml/badge.svg)](https://github.com/BintaTD/incident-tracker-devsecops/actions/workflows/pipeline.yml)

Une application web de gestion d'incidents de sécurité, avec un pipeline qui
la contrôle à chaque modification et un déploiement entièrement décrit en code.

**Objectif :** intégrer la sécurité à chaque étape, du commit jusqu'au
déploiement (DevSecOps), et pas seulement à la fin.

![L'application en HTTPS](docs/captures/appli-https.png)

## Le pipeline

```mermaid
flowchart TD
    A["git push"] --> B["Semgrep : failles dans le code"]
    B --> C["Gitleaks : secrets dans le code et l'historique"]
    C --> D["Construction et lancement avec Docker"]
    D --> E["Trivy : failles connues dans l'image"]
    E --> F["ZAP : test de l'application en marche"]
    F --> G["Pipeline vert"]
    B & C & E & F -. rapports .-> H["Rapports archivés à chaque exécution"]
```

Si un contrôle échoue, les suivants ne se lancent pas. Les contrôles les plus
rapides passent en premier, pour détecter un problème le plus tôt possible.

| Contrôle | Outil | Ce qu'il cherche |
|---|---|---|
| Analyse du code (SAST) | Semgrep | Écritures dangereuses, comme une injection SQL |
| Secrets | Gitleaks | Mots de passe et clés, même dans les anciens commits |
| Dépendances et image (SCA) | Trivy | Failles connues (CVE) des bibliothèques et du système |
| Application en marche (DAST) | OWASP ZAP | Problèmes visibles de l'extérieur, comme un en-tête manquant |

Ce qui bloque, ce qui est toléré et pourquoi :
[politique de blocage](docs/politique-blocage.md).

## Les contrôles bloquent vraiment

**Un faux secret, ajouté sur une branche de test, est bloqué par Gitleaks :**

![Gitleaks bloque un faux secret](docs/captures/gitleaks-rouge.png)

**Des injections volontaires sont bloquées par Semgrep :**

![Semgrep bloque des injections](docs/captures/semgrep-rouge.png)

**Trivy a trouvé 5 vraies failles de niveau HIGH.** Elles venaient de
bibliothèques embarquées par `pip`, inutile une fois l'application installée.
Je l'ai donc retiré de l'image finale.

| Avant | Après |
|---|---|
| ![5 failles](docs/captures/trivy-avant.png) | ![0 faille](docs/captures/trivy-apres.png) |

**ZAP a signalé des en-têtes de sécurité manquants**, ajoutés depuis dans
`app.py` (CSP, X-Frame-Options, etc.).

## Le déploiement

Vagrant crée une machine virtuelle Ubuntu, puis Ansible installe et configure
tout. La machine a été détruite puis recréée avec une seule commande pour
vérifier que le résultat est reproductible.

```mermaid
flowchart LR
    N["Navigateur"] -- "HTTPS, port 8443" --> X["nginx, port 443"]
    subgraph VM["VM Ubuntu avec pare-feu"]
        X --> A["Application Flask"]
        A --> P[(PostgreSQL)]
    end
```

| Choix de durcissement | Raison |
|---|---|
| nginx devant l'application | L'application n'est jamais exposée directement |
| HTTPS (TLS 1.2 et 1.3) | Les mots de passe ne passent pas en clair |
| Pare-feu : ports 22 et 443 seulement | Limite ce qui est accessible de l'extérieur |
| Secrets générés dans la machine | Aucun secret dans le dépôt |
| Application lancée sans droits root | Limite les dégâts en cas d'attaque |

## Lancer le projet

**Avec Docker**, sur http://127.0.0.1:5000 :

```bash
printf 'SECRET_KEY=%s\nDB_PASSWORD=%s\n' "$(openssl rand -hex 32)" "$(openssl rand -hex 32)" > .env
docker compose up --build -d
docker compose exec app flask creer-utilisateur alice analyste
```

**Avec la machine virtuelle** (Vagrant, VirtualBox et Ansible nécessaires),
sur https://127.0.0.1:8443 :

```bash
vagrant up
vagrant ssh -c "cd /opt/incident-tracker && sudo docker compose exec app flask creer-utilisateur alice analyste"
```

Le navigateur affiche un avertissement, car le certificat est auto-signé.

## L'application

Un demandeur crée des tickets. Un analyste les consulte, les recherche et
change leur statut.

Protections dans le code : requêtes SQL paramétrées, mots de passe hachés,
jetons CSRF, droits vérifiés côté serveur et tentatives de connexion limitées.

**Technologies :** Python, Flask, PostgreSQL, Docker, GitHub Actions, Vagrant,
Ansible, nginx.

Données, droits et risques : [cadrage](docs/cadrage.md).

## Limites connues

- ZAP n'a pas de compte : il ne teste que les pages visibles sans connexion.
- Le scan ZAP observe les réponses, mais n'envoie pas d'attaques.
- Les droits d'accès ne sont pas vérifiés par des tests automatiques.
- Le certificat est auto-signé. En production, il viendrait d'une autorité
  reconnue.
- Le déploiement se lance à la main, car GitHub n'a pas accès à la machine
  virtuelle locale.
- La limite de tentatives de connexion est commune à tous les visiteurs :
  derrière nginx, l'application ne voit pas leur adresse réelle.

## Auteure

Fatoumata Binta Diallo, élève-ingénieure en Sécurité des Technologies
Informatiques à l'INSA Centre Val de Loire
