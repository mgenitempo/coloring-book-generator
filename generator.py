import argparse
import os
import re
import sys
from typing import Literal

from openai import OpenAI

try:
    from anthropic import Anthropic
except Exception:
    Anthropic = None

Provider = Literal["openai", "claude"]


def load_dotenv_if_present(dotenv_path: str = ".env") -> None:
    if not os.path.exists(dotenv_path):
        return

    with open(dotenv_path, "r", encoding="utf-8") as file:
        for raw_line in file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


def build_user_prompt(
    theme: str,
    age_range: str,
    complexity: str,
    extra_notes: str,
    previous_titles: list[str] | None = None,
) -> str:
    base = (
        "Create one high-quality coloring-book image prompt. "
        "The output should describe black-and-white line art only, with clean outlines, no shading, "
        "no grayscale, no color, no text, and a plain white background."
    )

    details = [
        f"Theme: {theme}",
        f"Target age range: {age_range}",
        f"Complexity level: {complexity}",
    ]

    if extra_notes.strip():
        details.append(f"Extra notes: {extra_notes.strip()}")

    if previous_titles:
        listed = "; ".join(previous_titles)
        details.append(
            "Pages already created in this book: "
            f"{listed}. "
            "Make this page clearly distinct from those: choose a different main "
            "subject, character, or scene. Staying on theme is good, and shared "
            "settings are fine, but do not repeat the same focal subject or "
            "composition as a previous page."
        )

    formatting = (
        "Return exactly two sections:\n"
        "1) TITLE: a short page title\n"
        "2) PROMPT: the final generation prompt"
    )

    return f"{base}\n\n" + "\n".join(details) + "\n\n" + formatting


def generate_with_openai(
    model: str,
    prompt: str,
    api_key: str | None = None,
    base_url: str | None = None,
) -> str:
    api_key = (
        api_key
        or os.getenv("FEATHERLESS_KEY")
        or os.getenv("FEATHERLESS_API_KEY")
        or os.getenv("OPENAI_API_KEY")
    )
    if not api_key:
        raise RuntimeError(
            "No API key found. Set FEATHERLESS_KEY (or OPENAI_API_KEY), "
            "or pass --openai-api-key."
        )

    base_url = base_url or os.getenv("OPENAI_BASE_URL")

    # base_url=None keeps the default OpenAI endpoint; set it (e.g. to a
    # Featherless URL) to target any OpenAI-compatible provider.
    client = OpenAI(api_key=api_key, base_url=base_url)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You are an expert at writing safe, print-friendly coloring-book prompts.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.8,
    )

    return (response.choices[0].message.content or "").strip()


def generate_with_claude(model: str, prompt: str, api_key: str | None = None) -> str:
    if Anthropic is None:
        raise RuntimeError("anthropic package is not installed. Install it or switch to OpenAI.")

    api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set.")

    client = Anthropic(api_key=api_key)
    response = client.messages.create(
        model=model,
        max_tokens=600,
        temperature=0.8,
        system="You are an expert at writing safe, print-friendly coloring-book prompts.",
        messages=[{"role": "user", "content": prompt}],
    )

    chunks = []
    for content in response.content:
        text = getattr(content, "text", "")
        if text:
            chunks.append(text)

    return "\n".join(chunks).strip()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Coloring Book Prompt Generator")
    parser.add_argument("--theme", required=True, help="What should this page be about?")
    parser.add_argument("--age-range", default="6-10", help="Example: 4-6, 6-10, 10-14")
    parser.add_argument(
        "--complexity",
        default="medium",
        choices=["simple", "medium", "detailed"],
        help="Line/detail complexity",
    )
    parser.add_argument("--extra-notes", default="", help="Optional style constraints")
    parser.add_argument(
        "--count",
        type=int,
        default=1,
        help="Number of coloring-book pages to generate (default: 1).",
    )
    parser.add_argument(
        "--out",
        default=None,
        help="Folder to write each page to its own .txt file. "
        "Created if it doesn't exist. Pages are still echoed to the console.",
    )

    parser.add_argument(
        "--provider",
        default="openai",
        choices=["openai", "claude"],
        help="Default is OpenAI. Claude is used only when explicitly selected.",
    )
    parser.add_argument("--openai-model", default="Qwen/Qwen2.5-7B-Instruct")
    parser.add_argument(
        "--openai-base-url",
        default=None,
        help="OpenAI-compatible base URL. If omitted, OPENAI_BASE_URL is used "
        "(e.g. https://api.featherless.ai/v1 for Featherless).",
    )
    parser.add_argument("--claude-model", default="claude-3-7-sonnet-latest")
    parser.add_argument(
        "--openai-api-key",
        default=None,
        help="OpenAI API key. If omitted, OPENAI_API_KEY is used.",
    )
    parser.add_argument(
        "--anthropic-api-key",
        default=None,
        help="Anthropic API key. If omitted, ANTHROPIC_API_KEY is used.",
    )

    return parser.parse_args()


def slugify(text: str, fallback: str = "page") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (slug or fallback)[:60]


def extract_title(output: str) -> str:
    for line in output.splitlines():
        match = re.match(r"^\s*(?:\d+\)\s*)?TITLE:\s*(.+)$", line, re.IGNORECASE)
        if match:
            return match.group(1).strip()
    return ""


def generate_one(args: argparse.Namespace, user_prompt: str) -> str:
    provider: Provider = args.provider
    if provider == "claude":
        return generate_with_claude(
            args.claude_model,
            user_prompt,
            api_key=args.anthropic_api_key,
        )
    return generate_with_openai(
        args.openai_model,
        user_prompt,
        api_key=args.openai_api_key,
        base_url=args.openai_base_url,
    )


def main() -> int:
    load_dotenv_if_present()
    args = parse_args()

    if args.count < 1:
        print("Error: --count must be at least 1.", file=sys.stderr)
        return 1

    if args.out:
        os.makedirs(args.out, exist_ok=True)

    theme_slug = slugify(args.theme, fallback="coloring-page")
    pad = len(str(args.count))
    failures = 0
    previous_titles: list[str] = []

    for page in range(1, args.count + 1):
        if args.count > 1:
            print(f"===== PAGE {page} of {args.count} =====")
        user_prompt = build_user_prompt(
            theme=args.theme,
            age_range=args.age_range,
            complexity=args.complexity,
            extra_notes=args.extra_notes,
            previous_titles=previous_titles,
        )
        try:
            output = generate_one(args, user_prompt)
        except Exception as exc:
            failures += 1
            print(f"Error: {exc}", file=sys.stderr)
        else:
            print(output)
            title = extract_title(output)
            if title:
                previous_titles.append(title)
            if args.out:
                title_slug = slugify(title, fallback=theme_slug)
                filename = f"{page:0{pad}d}-{title_slug}.txt"
                path = os.path.join(args.out, filename)
                with open(path, "w", encoding="utf-8") as file:
                    file.write(output + "\n")
                print(f"[saved] {path}", file=sys.stderr)
        if page < args.count:
            print()

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
