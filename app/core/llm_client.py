from typing import Optional
from openai import AsyncOpenAI
from anthropic import AsyncAnthropic
from app.config import get_settings


class LLMClient:
    """Client LLM abstrait supportant plusieurs providers."""

    def __init__(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None,
    ):
        settings = get_settings()
        self.provider = provider or settings.DEFAULT_LLM_PROVIDER
        self.model = model or settings.DEFAULT_MODEL

        if self.provider == "openai":
            self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        elif self.provider == "anthropic":
            self.client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        else:
            raise ValueError(f"Provider non supporte: {self.provider}")

    async def complete(
        self,
        user_message: str,
        system: str = "",
        temperature: float = 0.0,
        max_tokens: int = 1000,
    ) -> str:
        """Genere une completion via le provider configure."""
        if self.provider == "openai":
            messages = []
            if system:
                messages.append({"role": "system", "content": system})
            messages.append({"role": "user", "content": user_message})

            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content

        elif self.provider == "anthropic":
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=system if system else "You are a helpful assistant.",
                messages=[{"role": "user", "content": user_message}],
                temperature=temperature,
            )
            return response.content[0].text
