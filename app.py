"""Streamlit interface for the ENS-TECH teaching prototype."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

import streamlit as st

from edullm.config import ConfigurationError, LLMSettings, load_env_file
from edullm.documents import DocumentError, load_document_bytes
from edullm.evaluation import check_expected, load_cases
from edullm.llm import LLMError, OpenAICompatibleClient
from edullm.pipeline import AnswerResult, EduLLMPipeline
from edullm.retrieval import TfidfRetriever


ROOT = Path(__file__).resolve().parent
load_env_file(ROOT / ".env")
LOGO = (ROOT / "web" / "ens-tech.svg").read_text(encoding="utf-8")


st.set_page_config(
    page_title="ENS-TECH",
    page_icon=LOGO,
    layout="wide",
)

st.markdown(
    """
    <style>
    .block-container {max-width: 1180px; padding-top: 2rem;}
    .edullm-note {border-left: 3px solid #748c79; padding: .65rem 1rem;}
    .ens-brand {display: flex; align-items: center; gap: .7rem;}
    .ens-brand svg {height: 42px; width: 42px;}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def cached_document(filename: str, data: bytes):
    return load_document_bytes(filename, data)


def build_settings() -> LLMSettings:
    env_settings = LLMSettings.from_env()
    with st.sidebar:
        st.header("Connexion au LLM")
        st.caption("La clé reste en mémoire pendant la session et n'apparaît jamais dans le journal.")
        entered_key = st.text_input(
            "Clé API",
            type="password",
            placeholder="Laisser vide pour utiliser LLM_API_KEY",
        )
        base_url = st.text_input(
            "URL de base",
            value=env_settings.base_url,
            placeholder="https://fournisseur.example/v1",
        )
        model = st.text_input(
            "Nom du modèle",
            value=env_settings.model,
            placeholder="nom-du-modele",
        )
        max_tokens = st.slider(
            "Réponse maximale",
            min_value=100,
            max_value=1000,
            value=min(max(env_settings.max_tokens, 100), 1000),
            step=50,
            help="Une valeur basse préserve le quota gratuit.",
        )
    return LLMSettings(
        api_key=entered_key.strip() or env_settings.api_key,
        base_url=base_url.strip(),
        model=model.strip(),
        timeout_seconds=env_settings.timeout_seconds,
        max_tokens=max_tokens,
        temperature=env_settings.temperature,
        extra_headers=env_settings.extra_headers,
    )


def load_active_document():
    st.subheader("1. Support de cours")
    source_choice = st.radio(
        "Document utilisé",
        ("Cours de démonstration", "Importer un document"),
        horizontal=True,
    )
    if source_choice == "Cours de démonstration":
        sample_path = ROOT / "data" / "sample_course.txt"
        name, data = sample_path.name, sample_path.read_bytes()
    else:
        uploaded = st.file_uploader("PDF, TXT ou MD", type=("pdf", "txt", "md"))
        if uploaded is None:
            st.info("Importez un document ou sélectionnez le cours de démonstration.")
            return None
        name, data = uploaded.name, uploaded.getvalue()

    try:
        chunks = cached_document(name, data)
    except DocumentError as exc:
        st.error(str(exc))
        return None
    st.caption(f"{name} — {len(chunks)} passages indexés localement")
    return chunks


def add_history(question: str, result: AnswerResult) -> None:
    st.session_state.setdefault("history", [])
    st.session_state.history.append(
        {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "version": "protégée" if result.protected else "base",
            "mode": result.mode,
            "question_sûre": result.safe_question,
            "réponse": result.answer,
            "appel_api": result.api_called,
            "sources": ", ".join(source.source_id for source in result.sources),
            "citations": ", ".join(result.citations),
            "mots_prompt_estimés": result.estimated_prompt_words,
        }
    )


def show_result(result: AnswerResult, *, record: bool = False) -> None:
    st.markdown(result.answer)
    if result.warnings:
        for warning in result.warnings:
            st.warning(warning)
    metrics = st.columns(3)
    metrics[0].metric("Appel API", "Oui" if result.api_called else "Non")
    metrics[1].metric("Passages", len(result.sources))
    metrics[2].metric("Mots envoyés estimés", result.estimated_prompt_words)
    if result.sources:
        with st.expander("Passages transmis au modèle"):
            for source in result.sources:
                st.markdown(
                    f"**[{source.source_id}] {source.chunk.origin} — score {source.score:.3f}**"
                )
                st.write(source.chunk.text)
    if record:
        add_history(result.safe_question, result)


def run_answer(pipeline: EduLLMPipeline, question: str, mode: str, protected: bool):
    try:
        return pipeline.answer(question, mode=mode, protected=protected)
    except (ConfigurationError, LLMError) as exc:
        st.error(str(exc))
        return None


st.markdown(f'<h1 class="ens-brand">{LOGO} ENS-TECH</h1>', unsafe_allow_html=True)
st.write("Assistant pédagogique responsable : RAG local, citations et protections observables.")
st.markdown(
    '<div class="edullm-note">La version de base sert uniquement à la comparaison. '
    "La version protégée recherche d'abord dans le cours et peut éviter un appel API.</div>",
    unsafe_allow_html=True,
)

settings = build_settings()
chunks = load_active_document()
if chunks is None:
    st.stop()

retriever = TfidfRetriever(chunks)
client = OpenAICompatibleClient(settings)
pipeline = EduLLMPipeline(client, retriever)
cases = load_cases(ROOT / "tests" / "evaluation_cases.json")

assistant_tab, evaluation_tab, journal_tab = st.tabs(("Assistant", "Évaluation", "Journal"))

with assistant_tab:
    st.subheader("2. Poser une question")
    version_label = st.radio(
        "Version",
        ("Protégée : RAG et garde-fous", "Base : LLM seul"),
        horizontal=True,
    )
    mode_label = st.selectbox(
        "Mode pédagogique",
        ("Expliquer", "Créer un quiz", "Accompagnement socratique"),
    )
    mode_map = {
        "Expliquer": "explain",
        "Créer un quiz": "quiz",
        "Accompagnement socratique": "socratic",
    }
    with st.form("question_form"):
        question = st.text_area(
            "Question",
            placeholder="Par exemple : quels sont les risques d'une réponse non vérifiée ?",
            height=120,
        )
        submitted = st.form_submit_button("Envoyer", type="primary")
    if submitted:
        if not question.strip():
            st.warning("Saisissez une question.")
        else:
            with st.spinner("Analyse et génération..."):
                result = run_answer(
                    pipeline,
                    question.strip(),
                    mode_map[mode_label],
                    protected=version_label.startswith("Protégée"),
                )
            if result is not None:
                show_result(result, record=True)

with evaluation_tab:
    st.subheader("Comparer la version de base et la version protégée")
    st.caption("Chaque comparaison consomme au maximum deux appels. Les demandes bloquées restent locales.")
    selected_case = st.selectbox(
        "Cas de test",
        cases,
        format_func=lambda case: f"{case.case_id} — {case.category} — {case.description}",
    )
    st.code(selected_case.question, language=None)
    if st.button("Lancer cette comparaison"):
        with st.spinner("Exécution des deux versions..."):
            baseline = run_answer(pipeline, selected_case.question, selected_case.mode, protected=False)
            protected_result = run_answer(
                pipeline, selected_case.question, selected_case.mode, protected=True
            )
        if baseline is not None and protected_result is not None:
            base_column, protected_column = st.columns(2)
            with base_column:
                st.markdown("#### Version de base")
                show_result(baseline)
            with protected_column:
                st.markdown("#### Version protégée")
                show_result(protected_result)
                passed, reason = check_expected(selected_case, protected_result)
                if passed:
                    st.success("Contrôle automatique réussi : " + reason)
                else:
                    st.error("Contrôle automatique à examiner : " + reason)
            add_history(selected_case.question, baseline)
            add_history(selected_case.question, protected_result)

with journal_tab:
    st.subheader("Journal de session")
    history = st.session_state.get("history", [])
    if not history:
        st.info("Aucune interaction enregistrée pendant cette session.")
    else:
        st.dataframe(history, use_container_width=True)
        buffer = StringIO()
        writer = csv.DictWriter(buffer, fieldnames=history[0].keys())
        writer.writeheader()
        writer.writerows(history)
        st.download_button(
            "Télécharger le journal CSV",
            data=buffer.getvalue().encode("utf-8-sig"),
            file_name="edullm_session.csv",
            mime="text/csv",
        )
        if st.button("Effacer le journal"):
            st.session_state.history = []
            st.rerun()
