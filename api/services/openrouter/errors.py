"""OpenRouter error hierarchy."""


class OpenRouterError(Exception):
    """OpenRouter did not return a JSON body."""


class OpenRouterKeyMissing(OpenRouterError):
    """OPENROUTER_API_KEY is blank."""


class OpenRouterTimeout(OpenRouterError):
    """The request exceeded its timeout."""


class OpenRouterRequestFailed(OpenRouterError):
    """The connection failed or the status was not 200."""


class OpenRouterResponseInvalid(OpenRouterError):
    """The body was not JSON."""
