"""Azure AI Foundry connection via the OpenAI SDK pointed at Azure."""

import os

from openai import AzureOpenAI


def get_client() -> AzureOpenAI:
    """Return a configured AzureOpenAI client."""
    return AzureOpenAI(
        azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
        api_key=os.environ["AZURE_OPENAI_API_KEY"],
        api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-12-01-preview"),
    )


DEPLOYMENT: str = os.environ.get("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")
