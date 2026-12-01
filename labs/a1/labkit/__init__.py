"""labkit: a thin, vendor-neutral model adapter for the FDE labs.

Standard library only. One function, ``complete()``, talks to:

* ``recorded``   - replays saved fixtures. No key, no network, $0.
* ``openai``     - OpenAI Chat Completions.
* ``openrouter`` - OpenAI-compatible (OpenRouter, incl. ':free' models).
* ``gemini``     - Gemini through its OpenAI-compatible endpoint.
* ``ollama``     - local model, OpenAI-compatible, no key.
* ``lmstudio``   - local model, OpenAI-compatible, no key.
* ``anthropic``  - Anthropic Messages API.

The labs never send your key anywhere except the provider you chose.
"""

from .adapter import Completion, complete, describe_settings
from .budget import Budget, BudgetExceeded
from .config import Settings, load_settings
from .errors import LabError, ProviderError

__all__ = [
    "Budget",
    "BudgetExceeded",
    "Completion",
    "complete",
    "describe_settings",
    "Settings",
    "load_settings",
    "LabError",
    "ProviderError",
]

__version__ = "1.2.0"
