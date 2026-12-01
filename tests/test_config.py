import unittest

from edullm.config import ConfigurationError, LLMSettings


class ConfigTests(unittest.TestCase):
    def test_endpoint_accepts_base_or_full_path(self):
        base = LLMSettings(api_key="k", base_url="https://example.test/v1", model="m")
        full = LLMSettings(
            api_key="k",
            base_url="https://example.test/v1/chat/completions",
            model="m",
        )
        self.assertEqual(base.endpoint, "https://example.test/v1/chat/completions")
        self.assertEqual(full.endpoint, "https://example.test/v1/chat/completions")

    def test_missing_configuration_is_reported(self):
        with self.assertRaises(ConfigurationError):
            LLMSettings().validate()


if __name__ == "__main__":
    unittest.main()
