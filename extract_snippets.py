
import json
import re
import argparse
from pathlib import Path


def extract_snippets(file_path, default_version):

    path = Path(file_path)

    lines = path.read_text(
        encoding="utf-8-sig"
    ).splitlines()

    snippets = []

    fence = None
    info = []
    code_lines = []
    start_line = 0

    for line_number, line in enumerate(lines, start=1):

        if fence is None:

            # Detect opening Markdown code fence
            match = re.match(
                r"^ {0,3}(`{3,}|~{3,})(.*)$",
                line
            )

            if match:

                fence = match.group(1)
                info = match.group(2).strip().split()
                code_lines = []
                start_line = line_number + 1

            continue

        # Detect matching closing code fence
        closing_pattern = (
            r"^ {0,3}"
            + re.escape(fence[0])
            + "{" + str(len(fence)) + ",}"
            + r"\s*$"
        )

        if re.match(closing_pattern, line):

            # Process Python examples only
            if info and info[0].lower() in {"python", "py"}:

                version = default_version
                example_type = "unknown"

                for label in info[1:]:

                    if label.startswith("version="):
                        version = label.split("=", 1)[1]

                    elif label in {"executable", "pseudocode"}:
                        example_type = label

                snippet = {
                    "id": f"S{len(snippets) + 1:03d}",
                    "language": "python",
                    "sdk_version": version,
                    "example_type": example_type,
                    "code": "\n".join(code_lines),
                    "documentation_reference": {
                        "file": path.name,
                        "start_line": start_line,
                        "end_line": line_number - 1
                    }
                }

                snippets.append(snippet)

            fence = None
            info = []
            code_lines = []

        else:
            code_lines.append(line)

    if fence is not None:
        raise ValueError("Unclosed Markdown code block")

    return snippets


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Extract SDK documentation snippets"
    )

    parser.add_argument("--docs", required=True)
    parser.add_argument("--sdk-version", required=True)
    parser.add_argument(
        "--output",
        default="extracted_snippets.json"
    )

    args = parser.parse_args()

    snippets = extract_snippets(
        args.docs,
        args.sdk_version
    )

    with open(args.output, "w", encoding="utf-8") as file:
        json.dump(snippets, file, indent=4)

    print("Extracted snippets:", len(snippets))
    print("Output:", args.output)
