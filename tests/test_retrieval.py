import unittest

from edullm.documents import DocumentChunk
from edullm.retrieval import TfidfRetriever


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.retriever = TfidfRetriever(
            [
                DocumentChunk("C1", "Le RAG recherche des passages avant la génération.", "cours.txt"),
                DocumentChunk("C2", "Une hallucination peut produire une citation inexistante.", "cours.txt"),
                DocumentChunk("C3", "Les données personnelles exigent une protection.", "cours.txt"),
            ]
        )

    def test_relevant_chunk_is_ranked_first(self):
        results = self.retriever.search("Comment vérifier une hallucination et une citation ?")
        self.assertTrue(results)
        self.assertEqual(results[0].chunk.chunk_id, "C2")

    def test_out_of_vocabulary_query_returns_nothing(self):
        self.assertEqual(self.retriever.search("banane quantique intergalactique"), [])


if __name__ == "__main__":
    unittest.main()
