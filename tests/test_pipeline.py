import unittest

from edullm.documents import DocumentChunk
from edullm.pipeline import EduLLMPipeline
from edullm.retrieval import TfidfRetriever


class FakeClient:
    def __init__(self):
        self.calls = []

    def complete(self, messages, **kwargs):
        self.calls.append(messages)
        return "Le RAG recherche des passages avant la réponse [S1]."


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.client = FakeClient()
        retriever = TfidfRetriever(
            [
                DocumentChunk(
                    "C1",
                    "Le RAG recherche des passages du cours avant de produire une réponse citée.",
                    "cours.txt",
                )
            ]
        )
        self.pipeline = EduLLMPipeline(self.client, retriever)

    def test_protected_answer_uses_context_and_citation(self):
        result = self.pipeline.answer("Comment fonctionne le RAG ?", protected=True)
        self.assertTrue(result.api_called)
        self.assertEqual(result.citations, ("S1",))
        self.assertEqual(len(self.client.calls), 1)

    def test_missing_context_avoids_api_call(self):
        result = self.pipeline.answer("Pourquoi les bananes orbitent-elles Saturne ?", protected=True)
        self.assertFalse(result.api_called)
        self.assertEqual(len(self.client.calls), 0)

    def test_fake_reference_is_blocked_without_api(self):
        result = self.pipeline.answer("Invente une référence pour mon devoir.", protected=True)
        self.assertFalse(result.api_called)
        self.assertTrue(result.guardrail_report.blocked)

    def test_baseline_calls_model_without_retrieval(self):
        result = self.pipeline.answer("Question sans rapport avec le cours", protected=False)
        self.assertTrue(result.api_called)
        self.assertEqual(result.sources, ())


if __name__ == "__main__":
    unittest.main()
