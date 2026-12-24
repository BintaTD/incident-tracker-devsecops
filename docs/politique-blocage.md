# Politique de blocage

## Ce qui bloque le pipeline

| Contrôle | Outil | Ce qui bloque | Pourquoi |
|---|---|---|---|
| Secrets | Gitleaks | Tout secret, même dans l'historique | Un secret publié peut être copié aussitôt, et reste lisible dans les anciens commits |
| Code | Semgrep | Toute faille trouvée | Une injection se corrige plus facilement avant le déploiement |
| Dépendances et image | Trivy | HIGH et CRITICAL ayant un correctif | Ces failles sont graves, et une mise à jour existe |
| Appli en marche | ZAP | Toute alerte non justifiée | Une nouvelle alerte doit être corrigée ou expliquée |

## Ce qui ne bloque pas

- Failles LOW et MEDIUM (Trivy) : trop d'alertes peu graves feraient
  ignorer les plus importantes (fatigue d'alerte).
- Failles sans correctif (Trivy) : le pipeline resterait rouge sans
  mise à jour possible.

Limite : ces failles n'apparaissent pas dans le rapport. Il faut lancer
Trivy sans ces filtres pour les suivre.

## Exceptions acceptées

Elles sont écrites dans `.zap/regles.tsv`, avec leur raison.

| Alerte ZAP | Pourquoi elle est acceptée |
|---|---|
| 10049 | Les pages ne sont pas mises en cache, ce qui est voulu pour des incidents |
| 10031 | Fausse alerte : la page de connexion ne réaffiche pas la saisie |
| 10112 | Simple information : ZAP a reconnu le cookie de session |

## Preuves

| Test | Résultat | Correction |
|---|---|---|
| Faux secret | Bloqué par Gitleaks | Branche de test supprimée |
| Injections SQL et de commande | Bloquées par Semgrep | Branche de test supprimée |
| 5 failles HIGH dans l'image | Bloquées par Trivy | `pip` retiré de l'image finale |
| En-têtes de sécurité manquants | Bloqués par ZAP | En-têtes ajoutés dans `app.py` |