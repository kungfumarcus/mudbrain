"""Loads and renders agent system prompt templates."""

import string
from pathlib import Path

_TEMPLATE = string.Template(
    (Path(__file__).parent / "prompts" / "system_prompt.txt").read_text(encoding="utf-8")
)


def build_system_prompt(
    character_name: str,
    character_class: str,
    output_token_weight: float = 5.0,
) -> str:
    return _TEMPLATE.substitute(
        character_name=character_name,
        character_class=character_class,
        output_token_weight=f"{output_token_weight:g}",
    )
