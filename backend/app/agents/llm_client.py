from typing import Any
from app.core.config import get_settings


class LlmClient:
    """Thin LLM adapter.

    Default mode is deterministic mock output so the repository runs without keys.
    Set USE_MOCK_LLM=false and OPENAI_API_KEY to use a real model.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    def generate(self, *, system: str, user: str, temperature: float = 0.2) -> str:
        if self.settings.use_mock_llm or not self.settings.openai_api_key:
            return ""
        try:
            from openai import OpenAI

            client = OpenAI(api_key=self.settings.openai_api_key)
            response = client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=temperature,
            )
            return response.choices[0].message.content or ""
        except Exception as exc:
            return f"[LLM 调用失败，已回退到模板生成: {exc}]"
