import unittest

from edullm.documents import DocumentError, chunk_text, load_document_bytes


class DocumentTests(unittest.TestCase):
    def test_chunk_overlap_is_deterministic(self):
        words = " ".join(f"mot{i}" for i in range(60))
        chunks = chunk_text(words, "cours.txt", max_words=30, overlap_words=10)
        self.assertEqual(len(chunks), 3)
        self.assertEqual(chunks[0].text.split()[-10:], chunks[1].text.split()[:10])

    def test_text_document_loads(self):
        chunks = load_document_bytes("cours.txt", "Un cours court sur le RAG.".encode("utf-8"))
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0].source_name, "cours.txt")

    def test_unknown_extension_is_rejected(self):
        with self.assertRaises(DocumentError):
            load_document_bytes("cours.docx", b"data")


if __name__ == "__main__":
    unittest.main()
