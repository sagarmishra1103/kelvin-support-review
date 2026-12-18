import unittest

from fastapi.testclient import TestClient

from api import app
from review_support import ROOT, load_input, run_workflow
from workflow import InboxProcessor


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_input((ROOT / "data" / "sample.json").read_bytes())
        cls.client = TestClient(app)

    def test_openapi_exposes_request_example(self):
        schema = self.client.get("/openapi.json").json()
        body = schema["paths"]["/process"]["post"]["requestBody"]
        self.assertIn("inbox", body["content"]["application/json"]["example"])

    def test_process_matches_local_workflow(self):
        response = self.client.post("/process", json=self.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), run_workflow(self.data))
        self.assertEqual(len(response.json()), 24)

    def test_invalid_input_and_size_limit(self):
        self.assertEqual(self.client.post("/process", content=b"{").status_code, 422)
        self.assertEqual(self.client.post("/process", content=b"x" * 2_000_001).status_code, 413)
        data = {**self.data, "inbox": [self.data["inbox"][0]] * 2}
        self.assertEqual(self.client.post("/process", json=data).status_code, 422)

    def test_processor_is_repeatable_and_prioritizes_safety(self):
        processor = InboxProcessor(self.data)
        first = processor.process()
        self.assertEqual(first, processor.process())
        self.assertEqual(first[7]["route"], "privacy")
        self.assertEqual(first[10]["route"], "urgent_safety")
        self.assertEqual(first[13]["route"], "lookup_needed")
        self.assertEqual(first[6]["route"], "repeat_followup")


if __name__ == "__main__":
    unittest.main()
