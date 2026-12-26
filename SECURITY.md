# Périmètre vérifié

La version installable se limite aux 13 répertoires de skills de cette révision. Les versions antérieures dans l’historique Git conservent le code amont. Ne pas installer les anciens scripts par dessus cette sélection.

## Sélection

- Les instructions sont réécrites. Pas d'installateur, de hook, de sous-agent ou de mise à jour automatique. Les helpers lisent les données sur stdin ou les arguments et écrivent sur stdout/stderr. Le détecteur Luau parcourt en lecture les fichiers .luau du dossier indiqué, en ignorant les liens de fichiers. Lui fournir uniquement une racine source de confiance.
- Du simulateur amont, conservation du calcul de particules dans sim.cjs sans l'export de code. Le lanceur preview.cjs accepte cinq nombres bornés. Aucun chargement de CDN, HTML distant, serveur HTTP ou entrée arbitraire de scène.
- Reprise des volumes orientés de geom.py, des pondérations de score.py, de l'intervalle de rate.py et adaptation du détecteur check_ambiguous_calls.py. Nouveaux contrôles autonomes pour le reste. Les procédures Studio, Blender et de recherche passent par les outils autorisés de l’assistant.
- Écartés notamment les accès de saves.py aux données réelles, les envois Open Cloud et services de génération, les appels shell de scripts Kaggle, les remplacements d’instances de emit_probe.py et les nettoyages récursifs de répertoires. Ces capacités ne suffisent pas à établir une intention malveillante.
- Les helpers installés ne demandent ni authentification, ni accès réseau, ni écriture de fichier, ni création de processus. Les exemples sont synthétiques. Le vérificateur de dépôt verify.py est distinct des skills installés. Il lance les tests locaux et contrôle types de fichiers, imports et appels sensibles. Inspecter le diff avant de le lancer sur toute nouvelle révision.

## Limites

Il s’agit d'une revue de code et de tests ciblés. Les contrôles statiques ne constituent pas une preuve d'absence de vulnérabilité. Le système, les runtimes, les connecteurs et les entrées de projet restent des frontières de confiance. Restreindre les dossiers, les tailles d'entrées et les actions externes au besoin réel. Le comportement effectif de l’agent dépend des permissions de sa session.
