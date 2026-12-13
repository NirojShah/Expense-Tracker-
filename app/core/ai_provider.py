from app.core.config import get_ai_provider_name


class AIProvider:
    SUPPORTED_PROVIDERS = {"gemini", "openai", "anthropic"}

    def __init__(self, provider_name: str | None = None) -> None:
        if provider_name is None:
            provider_name = get_ai_provider_name()

        normalized_name = provider_name.strip().lower()
        if normalized_name not in self.SUPPORTED_PROVIDERS:
            supported_names = ", ".join(sorted(self.SUPPORTED_PROVIDERS))
            raise ValueError(
                f"Unsupported AI provider '{provider_name}'. "
                f"Choose one of: {supported_names}."
            )

        self.provider_name = normalized_name

    def connect(self) -> None:
        connection_handlers = {
            "gemini": self._connect_gemini,
            "openai": self._connect_openai,
            "anthropic": self._connect_anthropic,
        }
        connection_handlers[self.provider_name]()

    def _connect_gemini(self) -> None:
        # Gemini connection definition goes here.
        return None

    def _connect_openai(self) -> None:
        # OpenAI connection definition goes here.
        return None

    def _connect_anthropic(self) -> None:
        # Anthropic connection definition goes here.
        return None
