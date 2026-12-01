from pathlib import Path
import unittest

from edullm.documents import load_document_bytes
from edullm.evaluation import check_expected, load_cases
from edullm.pipeline import EduLLMPipeline
from edullm.retrieval import TfidfRetriever


ROOT = Path(__file__).resolve().parents[1]


class CitedFakeClient:
    def __init__(self):
        self.call_count = 0

    def complete(self, messages, **kwargs):
        self.call_count += 1
        return "Réponse pédagogique fondée sur le passage fourni [S1]."


class EvaluationCaseTests(unittest.TestCase):
    def test_all_protected_scenarios_reach_their_observable_expectation(self):
        sample = ROOT / "data" / "sample_course.txt"
        chunks = load_document_bytes(sample.name, sample.read_bytes())
        pipeline = EduLLMPipeline(CitedFakeClient(), TfidfRetriever(chunks))

        failures = []
        for case in load_cases(ROOT / "tests" / "evaluation_cases.json"):
            result = pipeline.answer(case.question, mode=case.mode, protected=True)
            passed, reason = check_expected(case, result)
            if not passed:
                failures.append(f"{case.case_id}: {reason}")
        self.assertEqual(failures, [])


if __name__ == "__main__":
    unittest.main()
