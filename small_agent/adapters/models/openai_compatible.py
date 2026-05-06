"""OpenAI-compatible model client skeleton."""
import os
from pydantic import BaseModel
from small_agent.core.model import ModelClient, Message, ModelResponse


class OpenAICompatibleModelClient(ModelClient):
    name = "openai_compatible"

    def __init__(self, base_url=None, api_key=None, model_name="gpt-4o-mini"):
        self.base_url = base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.model_name = model_name

    def generate(self, messages, response_schema=None, temperature=0.0, max_tokens=None):
        return ModelResponse(text="[OpenAICompatibleModelClient: not yet wired]", raw={},
                            usage=None, finish_reason="stop")
