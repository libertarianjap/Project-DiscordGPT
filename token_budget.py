
from functools import lru_cache

from huggingface_hub import hf_hub_download
from tokenizers import Tokenizer


TOKENIZER_REPOSITORY = "Qwen/Qwen3.5-9B"

DEFAULT_CONTEXT_BUDGET = 8192
MAX_REPLY_TOKENS = 1024
SAFETY_MARGIN = 512

MESSAGE_OVERHEAD = 12
PROMPT_OVERHEAD = 16


@lru_cache(maxsize=1)
def get_tokenizer():
    tokenizer_path = hf_hub_download(
        repo_id=TOKENIZER_REPOSITORY,
        filename="tokenizer.json",
        local_files_only=True,
        token=False
    )

    tokenizer = Tokenizer.from_file(tokenizer_path)

    if hasattr(tokenizer, "compile"):
        tokenizer = tokenizer.compile()

    return tokenizer


def count_tokens(text: str) -> int:
    tokenizer = get_tokenizer()

    return len(
        tokenizer.encode(
            text,
            add_special_tokens=False
        ).ids
    )


def estimate_message_tokens(message: dict) -> int:
    return (
        count_tokens(message["content"])
        + MESSAGE_OVERHEAD
    )


def estimate_prompt_tokens(messages: list[dict]) -> int:
    return PROMPT_OVERHEAD + sum(
        estimate_message_tokens(message)
        for message in messages
    )


def calculate_input_budget(
    model_context_length: int,
    context_budget: int = DEFAULT_CONTEXT_BUDGET
) -> int:

    available_context = min(
        model_context_length,
        context_budget
    )

    input_budget = (
        available_context
        - MAX_REPLY_TOKENS
        - SAFETY_MARGIN
    )

    if input_budget <= 0:
        raise ValueError(
            "Insufficient context capacity."
        )

    return input_budget


if __name__ == "__main__":
    print("Tokenizer:", TOKENIZER_REPOSITORY)
    print("English tokens:", count_tokens("Hello, world!"))
    print("Japanese tokens:", count_tokens("こんにちは。"))

    print(
        "Input budget (134144):",
        calculate_input_budget(134144)
    )

    print(
        "Input budget (4096):",
        calculate_input_budget(4096)
    )
