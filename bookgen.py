"""
bookgen.py - Generate a full coloring-book package from a style template + theme.

The LLM writes rich SCENES only; this script appends the template's fixed
STYLE_TAIL to every "[AR ..]" line, so each image prompt is self-contained for a
stateless image generator (no memory/context carried between generations).

Examples:
    python bookgen.py --style velvet-reverse --theme "A Day at the Carnival"
    python bookgen.py --style cozy --theme "The Lighthouse Keeper Cat" --count 12
    python bookgen.py --style cozy --theme "..." --openai-model "<big-featherless-model>"

Reads the API key from FEATHERLESS_KEY (or OPENAI_API_KEY) and the endpoint from
OPENAI_BASE_URL (.env). This is a meaty writing task — use a strong model; the
small default will produce weak packages.
"""

import argparse
import os
import re
import sys

from openai import OpenAI

STYLES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "styles")


def load_dotenv_if_present(dotenv_path: str = ".env") -> None:
    if not os.path.exists(dotenv_path):
        return
    with open(dotenv_path, "r", encoding="utf-8") as file:
        for raw in file:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key, value = key.strip(), value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


def extract_block(text: str, name: str, required: bool = True) -> str:
    m = re.search(rf"<!--\s*{name}\s*-->(.*?)<!--\s*/{name}\s*-->", text, re.DOTALL)
    if not m:
        if required:
            raise ValueError(f"Style template is missing the {name!r} marker block.")
        return ""
    return m.group(1).strip()


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "book"


def stamp_style_tail(package: str, style_tail: str) -> str:
    """Append the style tail to every line that begins with an [AR ..] tag."""
    out = []
    for line in package.splitlines():
        if re.match(r"^\s*\[AR\s", line):
            out.append(line.rstrip() + " " + style_tail)
        else:
            out.append(line)
    return "\n".join(out)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Coloring-book package generator")
    p.add_argument("--style", required=True, help="Style template name in styles/ (e.g. velvet-reverse)")
    p.add_argument("--theme", required=True, help="Book theme, e.g. 'A Day at the Carnival'")
    p.add_argument("--count", type=int, default=12, help="Number of interior pages")
    p.add_argument("--out", default="books", help="Output folder")
    p.add_argument("--openai-model", default="Qwen/Qwen3-30B-A3B-Instruct-2507")
    p.add_argument("--openai-base-url", default=None)
    p.add_argument("--openai-api-key", default=None)
    return p.parse_args()


def main() -> int:
    load_dotenv_if_present()
    args = parse_args()

    style_path = os.path.join(STYLES_DIR, f"{args.style}.md")
    if not os.path.exists(style_path):
        print(f"Error: style template not found: {style_path}", file=sys.stderr)
        return 1
    template = open(style_path, "r", encoding="utf-8").read()

    default_ar = extract_block(template, "DEFAULT_AR")
    style_tail = extract_block(template, "STYLE_TAIL")
    instruction = extract_block(template, "INSTRUCTION")
    negative = extract_block(template, "NEGATIVE", required=False)

    instruction = (
        instruction.replace("{THEME}", args.theme)
        .replace("{COUNT}", str(args.count))
        .replace("{DEFAULT_AR_TAG}", f"[AR {default_ar}]")
    )

    api_key = (
        args.openai_api_key
        or os.getenv("FEATHERLESS_KEY")
        or os.getenv("FEATHERLESS_API_KEY")
        or os.getenv("OPENAI_API_KEY")
    )
    if not api_key:
        print("Error: no API key (set FEATHERLESS_KEY or OPENAI_API_KEY).", file=sys.stderr)
        return 1

    client = OpenAI(api_key=api_key, base_url=args.openai_base_url or os.getenv("OPENAI_BASE_URL"))
    resp = client.chat.completions.create(
        model=args.openai_model,
        temperature=0.8,
        messages=[
            {"role": "system", "content": "You are an expert coloring-book author and SEO copywriter. Follow the output structure exactly."},
            {"role": "user", "content": instruction},
        ],
    )
    package = (resp.choices[0].message.content or "").strip()
    package = stamp_style_tail(package, style_tail)

    os.makedirs(args.out, exist_ok=True)
    header = f"# {args.theme} — Coloring Book Package\n# Style: {args.style}\n\n"
    if negative:
        header += (
            "## Negative Prompt (paste into tools that support it — Leonardo, SD, Seedream)\n"
            f"{negative}\n\n"
        )
    path = os.path.join(args.out, f"{slugify(args.theme)}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(header + package + "\n")
    print(f"[saved] {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
