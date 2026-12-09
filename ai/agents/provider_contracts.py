"""Shared provider configuration and request errors."""


class ProviderConfigurationError(ValueError):
    """The selected provider is missing required configuration."""


class ProviderRequestError(RuntimeError):
    """The provider request failed without exposing credentials."""


class ProviderAccessError(ProviderRequestError):
    """The provider rejected credentials, permissions, quota, or rate limits."""
