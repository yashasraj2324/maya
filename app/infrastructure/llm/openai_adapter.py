from collections.abc import Sequence
from typing import cast

from openai import AsyncAzureOpenAI, OpenAIError
from openai.types.responses import ResponseInputParam

from app.core.config import settings
from app.infrastructure.llm.interfaces import ChatMessage, LLMProvider


class OpenAIAdapter(LLMProvider):
    def __init__(self):
        self.client = AsyncAzureOpenAI(
            api_key=settings.AZURE_OPENAI_API_KEY,
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_version=settings.AZURE_OPENAI_API_VERSION,
            timeout=settings.LLM_TIMEOUT_SECONDS,
            max_retries=2,
        )

    async def generate(
        self,
        system_prompt: str,
        messages: Sequence[ChatMessage],
    ) -> str:
        try:
            # On Azure, `model` is the deployment name, not the base model name.
            response = await self.client.responses.create(
                model=settings.AZURE_OPENAI_DEPLOYMENT,
                instructions=system_prompt,
                input=cast(ResponseInputParam, messages),
            )
            output = response.output_text
            if not output:
                raise RuntimeError("The model returned an empty response")
            return output
        except OpenAIError as exc:
            raise RuntimeError("LLM provider request failed") from exc

    async def close(self):
        await self.client.close()
