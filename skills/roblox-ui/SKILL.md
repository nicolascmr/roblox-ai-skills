---
name: roblox-ui
description: "HUD Roblox, modales, zones tactiles et visibilité des BillboardGui par projection caméra et occlusion."
---

Applique les consignes du jeu et docs/ROBLOX_SKILLS.md si présent. Réutilise le thème et les contrôleurs existants. Compare les états simultanés et les zones tactiles après mise en page. --svg donne un plan annoté. Vérifie touchPairs et worldExcluded avant de conclure sur les chevauchements. Pour les invites 3D, compare la projection à la capture avec billboards.luau.

Pour les changements de périphérique et les captures divergentes, utiliser switch.json.

Contrôle facultatif depuis le dossier du skill

```sh
python3 -IB scripts/check.py < example.json
```

[Formats, options et limites](references/guide.md) à consulter au besoin. Distingue simulation et preuve en jeu.
