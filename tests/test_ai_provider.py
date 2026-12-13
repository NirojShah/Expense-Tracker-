import os
import unittest
from unittest.mock import patch

from app.core.ai_provider import AIProvider


class AIProviderTests(unittest.TestCase):
    def test_uses_provider_name_passed_by_caller(self) -> None:
        with patch.dict(os.environ, {"AI_PROVIDER": "openai"}):
            provider = AIProvider(" Gemini ")

        self.assertEqual(provider.provider_name, "gemini")

    def test_uses_provider_name_from_environment(self) -> None:
        with patch.dict(os.environ, {"AI_PROVIDER": "anthropic"}):
            provider = AIProvider()

        self.assertEqual(provider.provider_name, "anthropic")

    def test_connects_supported_provider(self) -> None:
        for provider_name in ("gemini", "openai", "anthropic"):
            with self.subTest(provider=provider_name):
                AIProvider(provider_name).connect()

    def test_rejects_unsupported_provider(self) -> None:
        with self.assertRaises(ValueError):
            AIProvider("unknown")


if __name__ == "__main__":
    unittest.main()
