---
name: roblox-game-health
description: "Playtests Roblox hors production, conversion, rétention, cohortes, Wilson, abandons et économie."
---

Applique les consignes du jeu et docs/ROBLOX_SKILLS.md si présent. N’utilise ni profils ni clés. Fixe l’horizon et la dernière journée complète avant de comparer deux périodes. Sans télémétrie, utilise scripts/playtest.py pour les observations anonymes, séparées des cohortes.

Contrôle facultatif depuis le dossier du skill

```sh
python3 -IB scripts/check.py < example.json
```

[Formats, options et limites](references/guide.md) à consulter au besoin. Distingue simulation et preuve en jeu.
