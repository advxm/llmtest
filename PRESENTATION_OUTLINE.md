# Trame de présentation

Titre proposé : **ChatGPT et l'enseignement supérieur : opportunités, risques et cadre d'usage**

Sous-titre : **Conception et audit d'un assistant pédagogique responsable**

## 1. Question de départ

Comment un assistant peut-il aider l'étudiant sans masquer les limites de ses réponses ni remplacer son raisonnement ?

Visuel : question d'étudiant à gauche, réponse générée à droite, point de vérification entre les deux.

## 2. Ce que produit un LLM

Présenter le rôle de la consigne et du contexte. Distinguer fluidité, preuve et exactitude.

Visuel : consigne, contexte, génération, réponse.

## 3. Opportunités dans l'enseignement supérieur

Montrer les fonctions retenues dans EduLLM : explication, quiz et accompagnement socratique.

Faire une courte démonstration avec le cours synthétique.

## 4. Le prototype EduLLM

Présenter l'architecture complète, depuis le document jusqu'à la réponse citée.

Expliquer que la recherche et les protections locales ne consomment pas de tokens.

## 5. Version de base

Montrer une réponse à une question dont l'information manque. Identifier les affirmations qui seraient difficiles à vérifier.

## 6. RAG local

Expliquer le découpage, TF-IDF, la sélection des trois passages et les identifiants de source.

Afficher un passage et la citation correspondante dans la réponse.

## 7. Risques observés

Présenter les scénarios techniques : information absente, fausse référence, données personnelles, devoir complet et injection de prompt.

## 8. Garde-fous implémentés

Montrer le masquage local, les blocages, le mode accompagnement et la neutralisation des instructions présentes dans les sources.

Préciser que ces mécanismes restent des exemples pédagogiques.

## 9. Protocole expérimental

Les deux versions reçoivent les mêmes questions. Les observations portent sur les appels API, les sources, les citations et les comportements de sécurité.

## 10. Résultats avant et après

Utiliser les valeurs du fichier `results/comparison.csv`. Ne présenter aucun pourcentage avant d'avoir réellement exécuté les tests.

Visuel : tableau comparatif de cinq cas maximum.

## 11. Cadre d'usage proposé

- Vert : explication, idées et révision avec vérification.
- Orange : rédaction, analyse et code avec déclaration et tests.
- Rouge : fausses sources, données non autorisées et travail généré présenté comme personnel.

## 12. Conclusion

Le prototype améliore la traçabilité mais ne transforme pas automatiquement une réponse en connaissance fiable. Le cadre d'usage doit relier l'outil, l'objectif pédagogique, les données et la forme d'évaluation.

Terminer avec une démonstration du journal et une limite observée pendant les tests.
