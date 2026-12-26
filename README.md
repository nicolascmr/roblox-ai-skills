# Roblox • Codex et Claude Code

Treize skills en français pour plusieurs jeux, avec des contrôles locaux sans clé ni service distant. Adaptation de [SyphoDev](https://www.youtube.com/@SyphoDev) à partir de [roblox-ai-skills, cf6891a](https://github.com/SyphoDev-yt/roblox-ai-skills/tree/cf6891a952c9dff7c6d102fc4fcedac8947bb90c). Voir [licence](LICENSE.txt), [mentions tierces](THIRD_PARTY_NOTICES.txt) et [périmètre de sécurité](SECURITY.md).

## Choisir un skill

Dans Codex, utiliser par exemple `$roblox-ui`. Dans Claude Code, utiliser `/roblox-ui`. La description permet aussi une sélection automatique. Les scripts sont des outils de contrôle, le travail de conception et d'intégration est guidé par chaque SKILL.md.

| Skill | Contrôle inclus |
|---|---|
| [roblox-ui](skills/roblox-ui/SKILL.md) | Rectangles sûrs, marges, chevauchements, cibles tactiles |
| [roblox-vfx](skills/roblox-vfx/SKILL.md) | Planche SVG déterministe d’une émission |
| [roblox-sfx](skills/roblox-sfx/SKILL.md) | Filtrage de mesures et banque de variantes |
| [roblox-3d-model](skills/roblox-3d-model/SKILL.md) | Budget de triangles et URI d'un GLB |
| [roblox-texture-gen](skills/roblox-texture-gen/SKILL.md) | Choix de l’outil et cohérence de la cible |
| [roblox-code](skills/roblox-code/SKILL.md) | Appels Luau ambigus |
| [roblox-map](skills/roblox-map/SKILL.md) | Passage d'un gabarit entre volumes orientés |
| [roblox-animation](skills/roblox-animation/SKILL.md) | Vitesse angulaire et raccord de boucle |
| [roblox-cutscene](skills/roblox-cutscene/SKILL.md) | Durée, continuité et rythme des plans |
| [roblox-liveops](skills/roblox-liveops/SKILL.md) | Simulation déterministe de paliers d’achat |
| [roblox-game-health](skills/roblox-game-health/SKILL.md) | Taux pondéré et intervalle de Wilson |
| [roblox-market-research](skills/roblox-market-research/SKILL.md) | Concentration d'un échantillon de jeux |
| [game-feasibility](skills/game-feasibility/SKILL.md) | Grille pondérée et risques bloquants |

## Installation globale sur macOS ou Linux

Depuis une révision revue, avec Python 3.10+ et Node.js, vérifier les sources puis exécuter `python3 -IB verify.py`. Le test utilise des données fictives, des processus locaux Python et Node et un dossier temporaire. N’exécuter que depuis un environnement de confiance.

Copier chaque dossier de skills dans ~/.agents/skills, puis créer un lien de même nom dans ~/.claude/skills. Ne remplacer aucun élément existant. Ce bloc pour bash ou zsh s'arrête en cas de conflit.

```sh
(
  set -eu
  mkdir -p "$HOME/.agents/skills" "$HOME/.claude/skills"
  for dir in skills/*; do
    for root in "$HOME/.agents/skills" "$HOME/.claude/skills"; do
      dest="$root/${dir##*/}"
      if [ -e "$dest" ] || [ -L "$dest" ]; then echo "Conflit $dest"; exit 1; fi
    done
  done
  for dir in skills/*; do
    name=${dir##*/}
    cp -R "$dir" "$HOME/.agents/skills/$name"
    ln -s "$HOME/.agents/skills/$name" "$HOME/.claude/skills/$name"
  done
)
```

Ouvrir une nouvelle session. Pour retirer un skill, vérifier la cible du lien Claude, retirer ce seul lien puis déplacer la copie du même nom hors du répertoire Codex. Les nouvelles révisions doivent être contrôlées avant remplacement.

## Nouveau jeu

Conserver le code, les identifiants, les règles et les budgets dans le dépôt du jeu. Documenter les sources et les critères dans AGENTS.md et CLAUDE.md. Un profil facultatif docs/ROBLOX_SKILLS.md peut préciser les modules par domaine, les contraintes Studio, les tests et la livraison. Aucun jeu par défaut. Les contrôles hors ligne ne remplacent pas les validations moteur. Les clients doivent disposer séparément des outils Studio ou Blender nécessaires aux opérations demandées.
