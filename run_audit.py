
import argparse
import json
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load_json(path):

    with open(path, "r", encoding="utf-8-sig") as file:
        return json.load(file)


def validate_inputs(manifest, snippets):

    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a JSON object")

    if not isinstance(manifest.get("sdk_name"), str):
        raise ValueError("Missing SDK name")

    versions = manifest.get("versions")

    if not isinstance(versions, dict) or not versions:
        raise ValueError("Missing SDK versions")

    for version, methods in versions.items():

        if not isinstance(methods, dict):
            raise ValueError("Invalid SDK methods")

        for name, method in methods.items():

            if not isinstance(method, dict):
                raise ValueError("Invalid method definition")

            params = method.get("required_parameters")

            if not isinstance(params, list) or not all(
                isinstance(p, str) for p in params
            ):
                raise ValueError("Invalid required parameters")

    if not isinstance(snippets, list) or not snippets:
        raise ValueError("Snippets must be a non-empty list")

    seen_ids = set()

    required_fields = [
        "id",
        "sdk_version",
        "example_type",
        "code"
    ]

    for snippet in snippets:

        if not isinstance(snippet, dict):
            raise ValueError("Invalid snippet")

        for field in required_fields:

            if not isinstance(snippet.get(field), str):
                raise ValueError("Missing or invalid field: " + field)

        if snippet["id"] in seen_ids:
            raise ValueError("Duplicate snippet ID")

        seen_ids.add(snippet["id"])


def run_pipeline(manifest_path, snippets_path):

    manifest = load_json(manifest_path)
    snippets = load_json(snippets_path)

    validate_inputs(manifest, snippets)

    # Generate a unique audit ID
    audit_id = uuid.uuid4().hex

    # Create a separate directory for this audit
    audit_dir = ROOT / "runs" / audit_id
    audit_dir.mkdir(parents=True)

    # Save validated customer inputs
    inputs = {
        "sdk_manifest.json": manifest,
        "snippets.json": snippets
    }

    for filename, data in inputs.items():

        with open(
            audit_dir / filename,
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(data, file, indent=4)

    # Run the existing trusted Python scripts
    scripts = [
        "audit.py",
        "ai_explainer.py",
        "validate_ai.py"
    ]

    for script in scripts:

        print("\nExecuting:", script, flush=True)

        subprocess.run(
            [sys.executable, str(ROOT / script)],
            cwd=audit_dir,
            check=True
        )

    print("\nAudit ID:", audit_id)
    print("Final report:", audit_dir / "validated_report.json")

    return audit_dir


# Accept customer file paths from the command line
if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="SDKGuard Audit Pipeline"
    )

    parser.add_argument("--manifest", required=True)
    parser.add_argument("--snippets", required=True)

    args = parser.parse_args()

    try:
        run_pipeline(args.manifest, args.snippets)

    except (
        ValueError,
        OSError,
        subprocess.CalledProcessError
    ) as error:

        print("Audit failed:", error)
        sys.exit(1)
