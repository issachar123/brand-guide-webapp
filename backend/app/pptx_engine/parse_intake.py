#!/usr/bin/env python3
"""
parse_intake.py

Parses a filled-in intake Markdown file (produced by generate_intake.py and
then edited by a human) back into a {field_id: answer_text} JSON mapping.

Looks for "### [field-id] label" headings and takes everything between the
"Answer:" line and the next "### [" heading (or "## " section heading) as
the answer. Blank answers or literal "N/A" are passed through as-is --
populate_template.py decides what to do with those (default: fall back to
leaving the original example text, which is why it's better to write N/A
explicitly than to leave something blank by accident).

Usage:
    python parse_intake.py filled_intake.md -o answers.json
"""
import argparse
import json
import re

FIELD_HEADING_RE = re.compile(r"^###\s*\[([a-z0-9\-]+)\]", re.MULTILINE)


def parse(text):
    answers = {}
    matches = list(FIELD_HEADING_RE.finditer(text))
    for i, m in enumerate(matches):
        field_id = m.group(1)
        block_start = m.end()
        block_end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = text[block_start:block_end]

        # answer is everything after the "Answer:" marker in this block
        ans_match = re.search(r"Answer:\s*\n?", block)
        if ans_match:
            answer_text = block[ans_match.end():]
        else:
            answer_text = block

        answer_text = answer_text.strip()
        # strip a trailing "*Example: ...*" line if the user left it in place
        answer_text = re.sub(r'\n?\*Example:.*\*\s*$', '', answer_text, flags=re.DOTALL).strip()

        answers[field_id] = answer_text

    return answers


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("intake_path")
    ap.add_argument("-o", "--output", default=None)
    args = ap.parse_args()

    with open(args.intake_path) as f:
        text = f.read()

    answers = parse(text)

    out = json.dumps(answers, indent=2, ensure_ascii=False)
    if args.output:
        with open(args.output, "w") as f:
            f.write(out)
        print(f"Parsed {len(answers)} answers to {args.output}")
    else:
        print(out)


if __name__ == "__main__":
    main()
