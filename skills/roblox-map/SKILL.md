---
name: roblox-map
description: "Trajectoires et obstacles Roblox, volumes balayés, accès, visibilité et comparaison avec les Blockcast de Studio."
---

Applique les consignes du jeu et docs/ROBLOX_SKILLS.md si présent. Utilise le gabarit physique réel et les obstacles filtrés par le jeu. Contrôle les poses et les intervalles en mouvement. --svg trace le plan XZ. Pour plusieurs tailles, utilise vehicles et compare les obstacles par gabarit. Pour comparer le calcul au moteur sur les mêmes segments, consulte blockcasts.luau.

Contrôle facultatif depuis le dossier du skill

```sh
python3 -IB scripts/check.py < example.json
```

[Formats, options et limites](references/guide.md) à consulter au besoin. Distingue simulation et preuve en jeu.
