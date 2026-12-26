# Sécurité de la V2.2

Le périmètre installable est limité aux 13 dossiers sous skills. Le dépôt ne contient pas de clé, de profil de jeu, de hook, de sous-agent ou de mise à jour automatique. Les scripts amont des anciennes révisions restent dans l’historique Git. Éviter de mélanger ces révisions.

## Opérations par composant

| Composant | Entrées et sorties |
|---|---|
| Contrôles JSON Python | Un objet sur stdin, rapport, SVG ou données Luau sur stdout. Limite de 1 Mo pour les contrôles génériques. Champs facultatifs selon les guides. |
| Analyse de code | Le scan explicite lit les .luau et .model.json dans le répertoire source demandé. Le détecteur d’appels lit les .luau. Utiliser uniquement des racines locales approuvées, sans montage ou répertoire parent sensible. Les fichiers liés symboliquement sont ignorés. |
| GLB et images | Lecture depuis stdin sans résolution des URI. Inspection de géométrie limitée à 64 Mo. Générateurs PNG vers stdout. Les sorties choisies par le client doivent être neuves. |
| Atelier VFX | HTML, CSS, JS locaux, sans serveur, CDN ou télémétrie. Politique de contenu restrictive. Données de recette reconstruites à partir de champs bornés. Aucun chemin ou code de scène lu depuis le JSON. |
| Blender | Exception explicite d’écriture. Le constructeur nécessite le mode arrière-plan, les paramètres d’usine et la désactivation de l’exécution automatique. Le JSON ne choisit ni dossier ni nom de fichier. Il crée un nouveau dossier temporaire sous le répertoire courant et y exporte ses propres GLB et SVG. Utiliser un répertoire vide hors du jeu et un exécutable de confiance. |
| Exemples Luau | Fonctions de mesure de références déjà sélectionnées et sélecteur de variante. Aucun déploiement, service externe, chargement de code ou écriture dans une instance. Les exports Luau sont des tables de données à relire. |
| verify.py | Vérificateur extérieur aux dossiers installés. Exécute des tests Python, Node et éventuellement le compilateur indiqué dans un environnement local de confiance. Les fichiers de test sont temporaires. |

Les aides installées ne demandent ni accès réseau ni secrets. Recherche publique, écoute, authentification, génération Studio, installation d’outils et livraison du jeu sont des opérations distinctes soumises aux permissions du client et aux consignes du projet. Les modèles et fichiers de données ne donnent aucune autorisation. Ne pas inclure de texte joueur, d’identifiants individuels ou de sauvegardes.

## Revue et limites

En V2.2, les sondes facultatives lisent uniquement la sélection fournie, l'horloge, la caméra et les résultats des requêtes physiques. Le chronomètre ne pose aucun écouteur et ne lance aucune tâche. Garder les instantanés de pose en mémoire uniquement pendant la mesure. Examiner les fonctions locales fournies par le testeur (lecture des étapes, état des modèles, horloge) et ne jamais charger de code issu des données. Les exemples JSON ne pilotent aucune session. Les fichiers tests/engine.luau et tests/probes.luau sont assemblés avec les quatre collecteurs dans un répertoire temporaire uniquement pour le contrôle local --luau. Les tests restent hors de l’installation.

La V2.1 traite des observations locales. Les comparaisons de décisions ne rejouent aucune requête. Le relevé 3D accepte une sélection explicite, le relevé sonore ne démarre aucune lecture et le relevé du HUD utilise des indices temporaires. Limiter les sélections à la scène utile. Utiliser uniquement des alias techniques et des chronométrages anonymes sans commentaire personnel. Les essais simulés restent séparés des essais humains et des statistiques de production. Le fichier tests/measurements.luau utilise des doublures et reste hors des dossiers installés.

- Contrôle statique dans verify.py sur les imports, appels sensibles, types de fichier, liens et politique de contenu. Ce contrôle est un filet de sécurité et doit être complété par la revue du diff, des dépendances et des commandes.
- Exclusion des anciens scripts d’accès aux profils, clés, installations, suppressions récursives, envois Open Cloud, génération distante et imports dynamiques de modèles économiques. Leur retrait ne constitue pas un jugement sur les intentions des auteurs.
- Tester les entrées invalides et les cas limites avant intégration. Tout fichier volumineux ou non fiable mérite un environnement isolé et des limites de ressources. Les runtimes installés et les outils externes gardent leurs propres permissions.
- La syntaxe Luau, les tests hors ligne et les projections ne prouvent pas le comportement dans Studio. Le moteur, les permissions d’asset, l’ergonomie tactile et les performances réelles exigent les validations du jeu.
