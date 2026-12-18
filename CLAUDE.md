# Consignes pour Claude Code

Réponds et écris en français.

## Avant toute action, lis

- `README.md`
- `docs/CONVENTIONS_APP.md`
- `docs/CORE_PATCHES.md`
- `docs/JOURNAL_APP.md`
- pour un asset : `assets-3d/CONVENTIONS.md` et `assets-3d/JOURNAL.md`, quand ils existent

## Git en lecture seule

- Applique la règle 12 de `docs/CONVENTIONS_APP.md` : seules les commandes Git qui ne font que lire sont permises.
- Pour supprimer ou déplacer un fichier, utilise les commandes du système.
- En fin d'étape : liste les fichiers créés, modifiés et supprimés, et propose un titre de commit « `<ÉTAPE> · <titre>` ».

## Méthode

- Une étape à la fois : rien hors du périmètre du prompt.
- Respecte la clause d'arrêt : devant elle, ou devant un doute bloquant, arrête-toi et pose la question.
- Ne rouvre aucune décision tranchée.
- Rapport complet dans `docs/rapports/<ÉTAPE>.md`, résumé court dans la fenêtre.
- Aucun secret dans le dépôt.
