
import os


# =========================
# AI Exceptions
# =========================

class AIConfigurationError(Exception):
    """Raised when the AI provider configuration is missing or invalid."""
    pass


class AIProviderError(Exception):
    """Raised when the AI provider request fails."""
    pass


class AIInvalidResponse(Exception):
    """Raised when the AI provider returns an invalid response."""
    pass


# =========================
# Base Provider
# =========================

class BaseProvider:
    def __init__(self, api_key, model, base_url=None):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url


# =========================
# Providers
# =========================

class OpenAIProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("OPENAI_API_KEY"),
            model=os.getenv("OPENAI_MODEL")
        )


class GeminiProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("GEMINI_API_KEY"),
            model=os.getenv("GEMINI_MODEL"),
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
        )


class OpenRouterProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("OPENROUTER_API_KEY"),
            model=os.getenv("OPENROUTER_MODEL"),
            base_url="https://openrouter.ai/api/v1"
        )


class GroqProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("GROQ_API_KEY"),
            model=os.getenv("GROQ_MODEL"),
            base_url="https://api.groq.com/openai/v1"
        )


class CerebrasProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("CEREBRAS_API_KEY"),
            model=os.getenv("CEREBRAS_MODEL"),
            base_url="https://api.cerebras.ai/v1"
        )


class TogetherProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("TOGETHER_API_KEY"),
            model=os.getenv("TOGETHER_MODEL"),
            base_url="https://api.together.xyz/v1"
        )


class DeepSeekProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            model=os.getenv("DEEPSEEK_MODEL"),
            base_url="https://api.deepseek.com"
        )


class MistralProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("MISTRAL_API_KEY"),
            model=os.getenv("MISTRAL_MODEL"),
            base_url="https://api.mistral.ai/v1"
        )


class XAIProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("XAI_API_KEY"),
            model=os.getenv("XAI_MODEL"),
            base_url="https://api.x.ai/v1"
        )


class PerplexityProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("PERPLEXITY_API_KEY"),
            model=os.getenv("PERPLEXITY_MODEL"),
            base_url="https://api.perplexity.ai"
        )


class SambaNovaProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("SAMBANOVA_API_KEY"),
            model=os.getenv("SAMBANOVA_MODEL"),
            base_url="https://api.sambanova.ai/v1"
        )


class FireworksProvider(BaseProvider):
    def __init__(self):
        super().__init__(
            api_key=os.getenv("FIREWORKS_API_KEY"),
            model=os.getenv("FIREWORKS_MODEL"),
            base_url="https://api.fireworks.ai/inference/v1"
        )
