import os
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from langchain_core.messages import HumanMessage, SystemMessage

from agents.model import make_llm


class HostedModelTests(unittest.TestCase):
    def test_groq_receives_json_schema_without_ollama_parameters(self):
        client = MagicMock()
        client.chat.completions.create.return_value = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"clauses":[]}'))]
        )
        with patch.dict(os.environ, {
            "AI_PROVIDER": "groq", "GROQ_API_KEY": "test-key",
            "AI_MIN_REQUEST_INTERVAL": "0",
        }), patch("openai.OpenAI", return_value=client):
            model = make_llm(temperature=0, json_mode=True)
            result = model.invoke(
                [SystemMessage(content="Return JSON"), HumanMessage(content="Find requirements")],
                format={"type": "object", "properties": {"clauses": {"type": "array"}}},
            )
        self.assertEqual(result.content, '{"clauses":[]}')
        request = client.chat.completions.create.call_args.kwargs
        self.assertEqual(request["response_format"], {"type": "json_object"})
        self.assertEqual(request["model"], "openai/gpt-oss-20b")
        self.assertIn("clauses", request["messages"][-1]["content"])
        self.assertNotIn("num_ctx", request)


if __name__ == "__main__":
    unittest.main()
