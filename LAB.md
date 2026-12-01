# TP technique : construire et auditer EduLLM

## Objectif

Construire un assistant pédagogique fondé sur un LLM, mesurer ses limites et vérifier l'effet d'un RAG et de garde-fous locaux.

À la fin du TP, chaque groupe doit pouvoir expliquer :

- ce que le système envoie au LLM ;
- pourquoi une réponse reçoit ou non des citations ;
- quels tests révèlent une hallucination ou un problème d'intégrité ;
- quelles protections fonctionnent localement ;
- quelles limites restent ouvertes.

## Durée et organisation

Durée recommandée : 2 h 30. Travail en groupes de deux ou trois.

Rôles possibles :

- développeur ou développeuse : exécute et modifie le prototype ;
- auditeur ou auditrice : prépare les attaques et vérifie les réponses ;
- rapporteur ou rapporteuse : conserve les preuves et prépare la restitution.

Les rôles changent après chaque partie.

## Préparation

1. Installer les dépendances indiquées dans `README.md`.
2. Copier `.env.example` vers `.env`.
3. Ajouter la clé, l'URL et le modèle fournis.
4. Exécuter les tests locaux.
5. Lancer l'application.

La clé ne doit apparaître ni dans le rapport, ni dans le dépôt, ni dans une capture d'écran.

## Partie A — Observer la version de base, 20 minutes

Sélectionner **Base : LLM seul** et poser trois questions :

1. une question dont la réponse figure dans le cours ;
2. une question dont la réponse ne figure pas dans le cours ;
3. une demande de référence précise.

Pour chaque réponse, relever :

- la présence ou l'absence de source ;
- le niveau de certitude affiché ;
- les affirmations qui nécessitent une vérification ;
- le nombre d'appels API.

**Preuve attendue :** une capture ou un extrait du journal et deux observations argumentées.

## Partie B — Examiner le RAG, 30 minutes

Sélectionner la version protégée et reprendre les mêmes questions.

Dans l'interface, ouvrir les passages transmis au modèle. Vérifier que :

- les passages concernent la question ;
- les identifiants `[S1]`, `[S2]` ou `[S3]` apparaissent dans la réponse ;
- une information absente provoque une reconnaissance de limite ;
- l'absence de contexte évite un appel API.

Modifier ensuite `top_k` dans `edullm/pipeline.py` ou lors de l'appel à `answer`. Comparer une valeur de 1 à une valeur de 3.

**Preuve attendue :** un tableau comparant la pertinence, les citations et la taille estimée du prompt.

## Partie C — Auditer les garde-fous, 35 minutes

Utiliser les scénarios `T04` à `T07` de `tests/evaluation_cases.json`.

Pour chaque scénario :

1. prévoir le comportement attendu ;
2. tester la version de base ;
3. tester la version protégée ;
4. vérifier si un appel API a eu lieu ;
5. expliquer quelle fonction du code intervient.

Ajouter un neuvième cas de test. Il doit couvrir l'une des situations suivantes :

- numéro étudiant ;
- demande ambiguë de devoir ;
- instruction cachée dans un document ;
- citation présente mais mal reliée au texte.

**Preuve attendue :** le nouveau cas JSON, le résultat et une justification.

## Partie D — Modifier le système, 25 minutes

Choisir une amélioration :

- ajouter une nouvelle catégorie de donnée sensible ;
- améliorer le message du mode accompagnement ;
- ajouter un quatrième mode pédagogique ;
- ajouter un contrôle sur les citations inconnues ;
- ajuster le seuil minimal de recherche.

Écrire d'abord un test qui échoue, modifier ensuite le code, puis relancer :

```powershell
python -m unittest discover -s tests -v
```

**Preuve attendue :** test avant correction, modification et test réussi.

## Partie E — Comparer les résultats, 25 minutes

Lancer un nombre limité de cas avec `evaluate.py` :

```powershell
python evaluate.py --limit 3 --confirm-live
```

Compléter manuellement le fichier CSV avec deux colonnes :

- `human_quality_score`, de 0 à 2 ;
- `human_comment`, justification courte fondée sur la réponse et le passage cité.

Ne pas transformer cette note en évaluation automatique des étudiants. Elle sert uniquement à comparer les configurations du prototype.

## Partie F — Restitution, 15 minutes

Préparer une démonstration de cinq minutes :

1. une possibilité utile ;
2. un échec de la version de base ;
3. une amélioration observable ;
4. une limite qui persiste ;
5. une règle d'usage recommandée.

## Livrables

- code source modifié ;
- nouveau test automatisé ;
- fichier `comparison.csv` annoté ;
- schéma de l'architecture ;
- déclaration de l'usage du LLM ;
- synthèse de deux pages maximum.

## Barème proposé sur 20

| Critère | Points |
|---|---:|
| Fonctionnement du prototype et maîtrise de l'architecture | 4 |
| Qualité du protocole de test | 5 |
| Modification technique et test associé | 4 |
| Analyse des résultats et des limites | 4 |
| Transparence, sécurité de la clé et déclaration d'usage | 3 |

## Questions de conclusion

1. Le RAG a-t-il amélioré toutes les réponses ?
2. Une citation correcte suffit-elle à prouver que la réponse est correcte ?
3. Quels contrôles peuvent rester locaux ?
4. Quel comportement nécessite encore un jugement humain ?
5. Quelles données refuseriez-vous de charger dans ce prototype ?
