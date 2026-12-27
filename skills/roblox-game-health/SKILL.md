---
name: roblox-game-health
description: "Playtests Roblox anonymes, temps de jeu, attentes et interventions, conversion, rétention et cohortes."
---

Applique les consignes du jeu et docs/ROBLOX_SKILLS.md si présent. N’utilise ni profils ni clés. Fixe l’horizon et la dernière journée complète avant de comparer deux périodes. Sans télémétrie, utilise scripts/playtest.py pour les observations anonymes, séparées des cohortes. Pour un chronométrage temporaire séparant les phases, utilise timer.luau.

Pour distinguer pilotage, sauvegarde et retour visuel, voir events.json.

Contrôle facultatif depuis le dossier du skill

```sh
python3 -IB scripts/check.py < example.json
```

[Formats, options et limites](references/guide.md) à consulter au besoin. Distingue simulation et preuve en jeu.
