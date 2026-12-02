"""labkit: a thin, vendor-neutral model adapter for the FDE labs.

Standard library only. One function, ``complete()``, talks to:

* ``recorded``   - replays saved fixtures. No key, no network, $0.
* ``openai``     - OpenAI Chat Completions, or the Responses API (LAB_API, and always for tools).
* ``openrouter`` - OpenAI-compatible (OpenRouter, incl. ':free' models).
                   LAB_REFERENCE=1 records a hosted reference run and refuses any
                   model id that does not end in ':free'. The key is OPENROUTER_API_KEY
                   from the environment; labkit never prints it.
* ``gemini``     - Gemini generateContent (native), or its OpenAI-compatible endpoint (LAB_API=openai).
* ``ollama``     - local model, OpenAI-compatible, no key.
* ``lmstudio``   - local model, OpenAI-compatible, no key.
* ``anthropic``  - Anthropic Messages API.

Native tool calling works on every live provider (``tools=``) and in recorded mode.
Reasoning effort comes from reasoning.json per route and model (see reasoning.py). LAB_REFERENCE=1 may raise max_tokens to a per-route floor so hosted reasoning models can finish.

The labs never send your key anywhere except the provider you chose.
"""

from .adapter import Completion, complete, describe_settings
from .budget import Budget, BudgetExceeded
from .config import Settings, load_settings
from .errors import LabError, ProviderError
from .reference import guard_reference_run, is_openrouter_free_model

__all__ = [
    "Budget",
    "BudgetExceeded",
    "Completion",
    "complete",
    "describe_settings",
    "Settings",
    "load_settings",
    "LabError",
    "guard_reference_run",
    "is_openrouter_free_model",
    "ProviderError",
]

__version__ = "1.3.1"
