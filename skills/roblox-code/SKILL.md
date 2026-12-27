---
name: roblox-code
description: "Luau et Rojo. Diagnostiquer appels ambigus, contrats réseau et incohérences de validation client-serveur."
---

Applique les consignes du jeu et docs/ROBLOX_SKILLS.md si présent. Conserve l’architecture et le niveau de typage du dépôt. Utilise seulement les contrôles utiles au défaut. Le scan d’appels prend un dossier source en argument. Pour les décisions observées, compare aussi chaque côté à la règle métier avec scripts/decisions.py.

Pour les constructions en grille, scripts/assembly.py contrôle la liaison à la racine et les dimensions.

Contrôle facultatif depuis le dossier du skill

```sh
python3 -IB scripts/check.py < example.json
```

[Formats, options et limites](references/guide.md) à consulter au besoin. Distingue simulation et preuve en jeu.
