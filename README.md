# Roblox V2.3 • Codex et Claude Code

Treize skills en français pour plusieurs jeux, avec des contrôles locaux sans clé ni service distant. Adaptation de [SyphoDev](https://www.youtube.com/@SyphoDev) à partir de [roblox-ai-skills, cf6891a](https://github.com/SyphoDev-yt/roblox-ai-skills/tree/cf6891a952c9dff7c6d102fc4fcedac8947bb90c). Voir [licence](LICENSE.txt), [mentions tierces](THIRD_PARTY_NOTICES.txt) et [périmètre de sécurité](SECURITY.md).

## V2.3 · réduire les faux positifs

Les quatre extensions restent facultatives. Depuis le répertoire du skill, exécuter les exemples hors ligne avec Python 3 et les options `-IB`.

| Skill | Contrôle | Exemple |
|---|---|---|
| roblox-ui | Origine de la capture et aller-retour entre clavier et tactile | `scripts/check.py < switch.json` |
| roblox-3d-model | Exclusion des modèles rangés des rayons, lots automatiques | [Relevé](skills/roblox-3d-model/references/guide.md) |
| roblox-game-health | Intervalles observés entre commande, confirmation et retour visuel | `scripts/playtest.py < events.json` |
| roblox-code | Continuité des assemblages en grille et variation du volume | `scripts/assembly.py < assembly.json` |

## V2.2 · comparer calcul et observation

Quatre collecteurs Luau facultatifs fonctionnent en mémoire dans un test autorisé. Les contrôles Python restent hors ligne. Les exemples ci-dessous utilisent des données synthétiques depuis le dossier du skill. Les commandes V2 et V2.1 restent disponibles.

| Guide | Mesure | Essai local |
|---|---|---|
| [Interface](skills/roblox-ui/references/guide.md) | Projection, distance, occlusion et lisibilité observée des BillboardGui | `python3 -IB scripts/check.py < billboards.json` |
| [Trajectoires](skills/roblox-map/references/guide.md) | Volumes géométriques et Blockcast pour chaque véhicule et segment | `python3 -IB scripts/check.py < casts.json` |
| [Playtest](skills/roblox-game-health/references/guide.md) | Temps de jeu, attentes et interventions par étape | `python3 -IB scripts/playtest.py < timed.json` |
| [Inventaire](skills/roblox-3d-model/references/guide.md) | Activité, stationnement, visibilité estimée et déplacements des réserves | `python3 -IB scripts/inventory.py < pool.json` |

## V2.1 · contrôles à la demande

Les treize noms et les commandes V2 restent utilisables. Six skills proposent des contrôles supplémentaires. Les guides expliquent comment relever les observations. Depuis le dossier du skill, exécuter `python3 -IB` suivi de la commande de la dernière colonne.

| Skill | Contrôle | Exemple synthétique |
|---|---|---|
| roblox-ui | Associer les extensions tactiles et isoler les interfaces 3D | `scripts/check.py < targets.json` |
| roblox-code | Comparer les décisions client et serveur au contrat, y compris les mutations | `scripts/decisions.py < decisions.json` |
| roblox-map | Parcourir un même trajet avec plusieurs volumes de collision | `scripts/check.py < vehicles.json` |
| roblox-3d-model | Distinguer les GLB sources et les objets effectivement instanciés | `scripts/inventory.py < inventory.json` |
| roblox-game-health | Compter les étapes et chronométrer des essais anonymes sans télémétrie | `scripts/playtest.py < playtest.json` |
| roblox-sfx | Comparer les sons attendus, déclenchés et entendus par action | `scripts/check.py < actions.json` |

## Choisir un outil

Utiliser par exemple `$roblox-ui` dans Codex ou `/roblox-ui` dans Claude Code. Les demandes en langage naturel restent possibles. Le nom et le résumé servent à la découverte. Le SKILL.md oriente vers la commande pertinente et un guide séparé. Aucun modèle, ID ou budget n’est lié à un jeu.

| Skill et guide | Fonctions disponibles |
|---|---|
| [roblox-ui](skills/roblox-ui/references/guide.md) | Mesures Luau, débordements de texte, marges, chevauchements, groupes, modales, schéma SVG, cadre PNG |
| [roblox-vfx](skills/roblox-vfx/references/guide.md) | [Atelier 3D local](skills/roblox-vfx/preview.html), simulation de bouffées, pics, validation des séquences, flipbooks PNG et tables Luau |
| [roblox-sfx](skills/roblox-sfx/references/guide.md) | Mesures, tri par rôle, rejets, rotation, volumes et export de banque |
| [roblox-3d-model](skills/roblox-3d-model/references/guide.md) | Analyse GLB par instance, topologie, couleurs, profil et assemblages Blender animés par lots |
| [roblox-texture-gen](skills/roblox-texture-gen/references/guide.md) | Diagnostic Image/Decal, SurfaceAppearance, base et variante |
| [roblox-code](skills/roblox-code/references/guide.md) | Analyse de dossier Luau et Rojo, contrats du projet, conversion de configuration |
| [roblox-map](skills/roblox-map/references/guide.md) | Volumes balayés, rayons, virages, visibilité et plan SVG |
| [roblox-animation](skills/roblox-animation/references/guide.md) | Axes et signes, canaux, vitesse de raccord, marqueurs et courbes SVG |
| [roblox-cutscene](skills/roblox-cutscene/references/guide.md) | Orientation, axe caméra, storyboard, cadence et recalage |
| [roblox-liveops](skills/roblox-liveops/references/guide.md) | Simulations de progression, profils, échecs, dépenses, contrôle des prix et des étapes |
| [roblox-game-health](skills/roblox-game-health/references/guide.md) | Cohortes matures, segments, Wilson, comparaison, abandons et quartiles |
| [roblox-market-research](skills/roblox-market-research/references/guide.md) | Concentration, âge et variantes, changements sur les univers communs |
| [game-feasibility](skills/game-feasibility/references/guide.md) | Justification des notes, plafonds par risque, comparaison et profil à 17 critères |

## Démarrage

Depuis un dossier de skill, remplacer les exemples synthétiques par les mesures appropriées. Les contrôles Python check.py acceptent du JSON sur stdin. Un code de sortie 1 indique un constat à traiter, 2 une entrée invalide. Les commandes spécialisées ont leur propre format. Les exemples ne constituent jamais une preuve pour un jeu.

```sh
cd skills/roblox-ui
python3 -IB scripts/check.py < example.json
cd ../roblox-vfx
node scripts/check.cjs < example.json
```

Ouvrir preview.html dans un navigateur local avec ses scripts et sa feuille de style. Le lien GitHub affiche les sources. Aucune connexion requise pour l’atelier. Utiliser les versions locales de confiance de Node.js 18+ et Python 3.10+. NumPy est nécessaire à measure.py et Pillow à nineslice.py. Blender est facultatif. Les nouvelles entrées obligatoires depuis V1 sont evidence pour game-feasibility, asOf et horizon pour roblox-game-health, day pour roblox-market-research. Les plafonds, seuils et conditions de boucle peuvent modifier les diagnostics.

## Vérification

Depuis la racine d’une révision revue, lancer `python3 -IB verify.py`. Ajouter --extras avec NumPy et Pillow. Ajouter --compiler suivi du chemin absolu de luau-compile pour vérifier les onze sources générées et fournies. Avec --luau suivi du chemin absolu du CLI luau, les sept collecteurs sont exécutés sur des doublures hors Studio. Blender, Studio et l’affichage du navigateur sont des tests distincts. Aucune dépendance n’est installée par ces commandes.

## Installation globale sur macOS ou Linux

Après vérification, pour une première installation, utiliser le bloc ci-dessous. Pour une mise à jour, comparer d’abord les copies à leur version d’origine puis déplacer uniquement les 13 dossiers inchangés vers une sauvegarde hors des chemins de découverte. Les liens Claude existants peuvent rester en place si leur cible est identique. Dans ce cas réinstaller uniquement les dossiers Codex, sans relancer le bloc de première installation.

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
