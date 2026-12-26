---
name: roblox-3d-model
description: "Modélisation Blender pour Roblox, contrôle GLB et comparaison des sources aux instances du jeu."
---

Applique les consignes du jeu et docs/ROBLOX_SKILLS.md si présent. Pour les dimensions et la topologie, lis la géométrie avec NumPy. Le contrôle glb.py sans dépendance ne lit que les métadonnées. Génération facultative en processus Blender séparé. Pour comparer sources et scène, utilise scripts/inventory.py et le relevé Luau du guide.

Contrôle facultatif depuis le dossier du skill

```sh
python3 -IB scripts/measure.py < modele.glb
```

[Formats, options et limites](references/guide.md) à consulter au besoin. Distingue simulation et preuve en jeu.
