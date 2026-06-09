"""Piece analysis via Azure AI and progression tracking."""

from __future__ import annotations

import json
from typing import Any

from .azure_client import DEPLOYMENT, get_client


ANALYSIS_PROMPT = """\
You are a music theory expert. Given a piece title, produce a JSON object with \
exactly this schema (no markdown fences, just raw JSON):

{{
  "key": "<key signature, e.g. B-flat major>",
  "form": "<overall form, e.g. Sonata-Allegro>",
  "time_signature": "<e.g. 4/4>",
  "concepts": [
    {{
      "id": "<snake_case identifier>",
      "name": "<Human Readable Name>",
      "description": "<one-sentence explanation of the concept as it appears in this piece>",
      "bar_reference": "<e.g. mm. 1-8, or 'overall'>"
    }}
  ],
  "suggested_order": ["<concept_id_1>", "<concept_id_2>", "..."]
}}

Be thorough — include every notable harmonic, melodic, rhythmic, and structural \
concept present in the piece. Order suggested_order from foundational to advanced.

Piece: {piece_title}
"""


def analyse_piece(piece_title: str) -> dict[str, Any]:
    """Call Azure AI to generate a concept map for the given piece."""
    client = get_client()
    response = client.chat.completions.create(
        model=DEPLOYMENT,
        messages=[
            {
                "role": "system",
                "content": "You are a music theory analysis assistant. Return only valid JSON.",
            },
            {
                "role": "user",
                "content": ANALYSIS_PROMPT.format(piece_title=piece_title),
            },
        ],
        temperature=0.3,
        max_tokens=4096,
    )
    raw = response.choices[0].message.content or "{}"
    # Strip potential markdown fences the model might add
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
    if raw.endswith("```"):
        raw = raw[: raw.rfind("```")]
    return json.loads(raw.strip())


# ---------------------------------------------------------------------------
# Progression helpers
# ---------------------------------------------------------------------------

VALID_STATUSES = ("pending", "introduced", "practiced", "mastered")


def next_concept(
    concept_ids: list[str],
    progress: dict[str, str],
) -> str | None:
    """Return the first concept that is not yet mastered, or None."""
    for cid in concept_ids:
        if progress.get(cid, "pending") != "mastered":
            return cid
    return None
