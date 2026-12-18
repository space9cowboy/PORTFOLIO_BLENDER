# Conventions de PORTFOLIO_BLENDER

Règles à respecter à chaque étape. On ne change jamais le numéro d'une règle : une règle abandonnée est barrée et remplacée par une nouvelle, ajoutée à la suite.

1. **Langue** : le français partout (documentation, commentaires, messages d'interface, rapports). Les noms de code (variables, fichiers) peuvent être en anglais s'ils suivent les usages de l'outil ; préciser le choix dans une règle quand la stack sera tranchée.
2. ~~**Git en lecture seule pour Claude Code** : seuls `git status`, `git diff`, `git log` et `git show` sont permis. Interdits : `git add`, `commit`, `rm`, `mv`, `checkout`, `switch`, `restore`, `stash`, `reset`, `merge`, `rebase`, `push`, `tag`. Pour supprimer ou déplacer un fichier, utiliser les commandes du système. En fin d'étape : lister les fichiers créés, modifiés et supprimés, et proposer un titre de commit « `<ÉTAPE> · <titre>` ».~~ Remplacée par la règle 12 (décision du 2026-12-14).
3. **Une étape à la fois** : ne rien faire hors du périmètre du prompt ; s'arrêter et poser la question devant une clause d'arrêt ou un doute bloquant ; ne pas rouvrir une décision notée comme tranchée.
4. **Preuves** : chaque critère d'acceptation est prouvé par une sortie de commande collée, un chiffre mesuré ou une capture ouverte et décrite. Jamais par une simple affirmation.
5. **Rapport** : complet, en français, dans `docs/rapports/<ÉTAPE>.md` (contenu : voir [docs/rapports/README.md](rapports/README.md)). Dans la fenêtre de Claude Code, seulement un résumé court.
6. **Journal** : une entrée par étape dans [docs/JOURNAL_APP.md](JOURNAL_APP.md), la plus récente en haut.
7. **Écarts au modèle template_api** : notés dans [docs/CORE_PATCHES.md](CORE_PATCHES.md), marqués « à remonter » quand c'est un défaut du modèle.
8. **Secrets** : aucun mot de passe, jeton, clé d'API ni adresse de serveur dans le dépôt ; `.env` n'est jamais versionné, seul un `.env.example` sans valeurs peut l'être.
9. **Node** : version de `.nvmrc` (24, changement décidé le 2026-12-14). Ne jamais changer de version majeure sans décision notée.
10. **Assets 3D** : uniquement par scripts bpy lancés avec `"$BLENDER_BIN" -b <fichier.blend> --factory-startup --python-exit-code 1 --python <script>`. Rien ne se modifie à la main dans un `.blend`. Règles détaillées dans `assets-3d/CONVENTIONS.md` (créé par A00).
11. **Captures d'écran** : dans `docs/captures/<étape>/`, non versionnées.
12. **Git en lecture seule pour Claude Code** (remplace la règle 2). Seules les commandes Git qui ne font que lire sont permises : `git status`, `git diff`, `git log`, `git show`, `git ls-files`, `git check-ignore`, `git rev-parse`, `git branch --show-current`, `git show-ref`, `git config --get`. Toute autre commande Git est interdite, en particulier `add`, `commit`, `rm`, `mv`, `checkout`, `switch`, `restore`, `stash`, `reset`, `merge`, `rebase`, `push`, `tag`, et `git branch` suivi d'un nom de branche. Pour supprimer ou déplacer un fichier, utiliser les commandes du système. En fin d'étape : lister les fichiers créés, modifiés et supprimés, et proposer un titre de commit « `<ÉTAPE> · <titre>` ».
