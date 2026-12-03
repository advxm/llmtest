# EduLLM

EduLLM est un prototype pédagogique qui compare deux manières d'utiliser un LLM dans l'enseignement supérieur :

- une version de base qui envoie directement la question au modèle ;
- une version protégée qui recherche dans un cours, cite les passages et applique des contrôles locaux.

Le projet sert à démontrer les opportunités, les risques et un cadre d'usage observable. Il ne constitue ni un système de notation automatique ni un outil prêt pour des données réelles d'étudiants.

## Architecture

[Editable Excalidraw diagram](docs/edullm-architecture.excalidraw) · [SVG preview](docs/edullm-architecture.svg) · [PNG preview](docs/edullm-architecture.png)

```text
PDF, TXT ou MD
      │
      ▼
Découpage en passages
      │
      ▼
Recherche TF-IDF locale ─── aucun token consommé
      │
      ▼
Masquage et garde-fous ─── aucun token consommé
      │
      ▼
Trois passages + question
      │
      ▼
API compatible OpenAI
      │
      ▼
Réponse, citations et journal de session
```

La recherche TF-IDF a volontairement été implémentée dans le projet. Elle reste simple à expliquer et ne consomme aucun token d'embedding.

## Contenu

```text
edullm/
├── web_app.py                   Serveur web local de la démo
├── web/index.html               Interface de comparaison dans le navigateur
├── app.py                       Interface Streamlit
├── cli.py                       Interface légère et mode aperçu
├── evaluate.py                  Comparaison en ligne de commande
├── edullm/
│   ├── config.py                Configuration et lecture de .env
│   ├── documents.py             Lecture et découpage des documents
│   ├── evaluation.py            Cas et contrôles automatiques
│   ├── guardrails.py            Confidentialité et intégrité
│   ├── llm.py                   Client HTTP compatible OpenAI
│   ├── pipeline.py              Orchestration complète
│   ├── prompts.py               Prompts et citations
│   └── retrieval.py             Recherche TF-IDF
├── data/sample_course.txt       Cours synthétique de démonstration
├── tests/                       Tests unitaires et scénarios d'audit
└── LAB.md                       Fiche de TP
```

## Lancer la démo web

Depuis le dossier du projet, lancez le serveur avec Python 3.10 ou une version ultérieure.

```sh
python web_app.py
```

Ouvrez <http://127.0.0.1:8501>. L’interface charge le cours de démonstration. Posez la même question en mode **Baseline**, puis en mode **Protected** pour comparer les réponses et lire les passages du cours. Pour obtenir des réponses du modèle, renseignez les paramètres décrits dans la section « Configuration de l’API ». Avec la configuration d’aperçu, la démonstration fonctionne localement.

## Installation de l’interface Streamlit

Créer un environnement virtuel est recommandé.

### PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Si l'alias `python` de Windows ne fonctionne pas, cette installation fournit souvent un exécutable accessible ainsi :

```powershell
& "$env:LOCALAPPDATA\Python\bin\python.exe" -m venv .venv
```

### macOS ou Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

## Configuration de l'API

Compléter `.env` avec les informations fournies par le service qui offre les tokens gratuits :

```dotenv
LLM_API_KEY=...
LLM_BASE_URL=https://adresse-fournie-par-le-service/v1
LLM_MODEL=nom-exact-du-modele
LLM_MAX_TOKENS=500
```

Le client utilise le format `chat/completions`. `LLM_BASE_URL` peut contenir l'URL de base ou l'URL complète terminée par `/chat/completions`.

Ne jamais publier `.env`, afficher la clé pendant la démonstration ou placer une clé dans une capture d'écran.

## Lancer l’interface Streamlit

```powershell
streamlit run app.py
```

Sur Windows, `run.ps1` choisit aussi l'installation Python locale :

```powershell
.\run.ps1
```

L'application contient trois onglets :

- **Assistant** pour poser une question ;
- **Évaluation** pour comparer un cas sur les deux versions ;
- **Journal** pour exporter les observations de la session.

### Aperçu sans dépendance et sans token

Le mode aperçu permet de vérifier immédiatement le chargement, la recherche, les garde-fous et la construction du prompt :

```powershell
python cli.py "Comment fonctionne le RAG ?" --preview --show-context
```

Pour utiliser ensuite la véritable API depuis la ligne de commande, retirer `--preview`.

## Lancer les tests sans utiliser de tokens

Les tests du noyau utilisent uniquement la bibliothèque standard de Python :

```powershell
python -m unittest discover -s tests -v
```

Ils vérifient le découpage, la recherche, le masquage, les blocages, la construction de la requête et l'absence d'appel lorsque le contexte manque.

## Évaluation avec l'API

Le script ne lance aucun appel sans confirmation explicite :

```powershell
python evaluate.py
```

Pour comparer trois cas, soit au maximum six appels :

```powershell
python evaluate.py --limit 3 --confirm-live
```

Le résultat est enregistré dans `results/comparison.csv`. Commencer avec un seul cas si le quota est très limité.

## Limites à présenter

- TF-IDF retrouve des mots proches, mais comprend moins bien les synonymes qu'un modèle d'embeddings.
- Une citation présente ne prouve pas que le modèle a correctement interprété le passage.
- Les expressions de détection sont des exemples pédagogiques et non une protection complète.
- Le prototype ne doit recevoir aucune copie réelle ou donnée personnelle sans autorisation institutionnelle.
- Le contrôle humain reste nécessaire pour la qualité, la sécurité et l'intégrité académique.

## Extension possible

Après la démonstration initiale, le groupe peut comparer TF-IDF à des embeddings locaux, ajouter un OCR pour les PDF scannés ou créer un tableau de bord de résultats. Chaque extension doit conserver un jeu de tests identique afin de rendre la comparaison interprétable.
