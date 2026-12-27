---
name: roblox-3d-model
description: "Modélisation Roblox, contrôle GLB et inventaire 3D des réserves, modèles actifs, visibles et déplacés."
---

Applique les consignes du jeu et docs/ROBLOX_SKILLS.md si présent. Pour les dimensions et la topologie, lis la géométrie avec NumPy. Le contrôle glb.py sans dépendance ne lit que les métadonnées. Génération facultative en processus Blender séparé. Pour comparer sources et scène, utilise scripts/inventory.py et le relevé Luau du guide. Pour les réserves, compare deux échantillons avec pool.luau.

Les sondes de visibilité ignorent les modèles rangés et se répartissent en lots.

Contrôle facultatif depuis le dossier du skill

```sh
python3 -IB scripts/measure.py < modele.glb
```

[Formats, options et limites](references/guide.md) à consulter au besoin. Distingue simulation et preuve en jeu.
