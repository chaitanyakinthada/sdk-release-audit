
import json
import ast
from collections import Counter

# Load existing input files
with open("sdk_manifest.json", "r") as file:
    manifest = json.load(file)

with open("snippets.json", "r") as file:
    snippets = json.load(file)


# Function to audit an individual snippet
def audit_snippet(snippet):

    version = snippet["sdk_version"]

    result = {
        "snippet_id": snippet["id"],
        "sdk_version": version,
        "original_code": snippet["code"],
        "documentation_reference": snippet.get("documentation_reference"),
        "method": None,
        "status": "HUMAN_REVIEW",
        "reason": None,
        "expected_parameters": [],
        "documented_parameters": [],
        "missing_parameters": [],
        "unexpected_parameters": [],
        "source_reference": None
    }

    # Handle pseudocode and non-executable examples
    if snippet["example_type"] != "executable":
        result["reason"] = "Non-executable example"
        return result

    # Retrieve the declared SDK version
    version_data = manifest["versions"].get(version)

    if version_data is None:
        result["reason"] = "Unknown SDK version"
        return result

    # Parse the documentation snippet
    try:
        tree = ast.parse(snippet["code"], mode="eval")
    except SyntaxError:
        result["reason"] = "Unsupported syntax"
        return result

    call = tree.body

    # Validate supported function calls
    if not isinstance(call, ast.Call):
        result["reason"] = "Unsupported example"
        return result

    if not isinstance(call.func, ast.Name):
        result["reason"] = "Unsupported method"
        return result

    if call.args or any(k.arg is None for k in call.keywords):
        result["reason"] = "Unsupported arguments"
        return result

    method_name = call.func.id
    result["method"] = method_name

    method = version_data.get(method_name)

    if method is None:
        result["reason"] = "Unknown method"
        return result

    # Extract and compare parameters
    expected = set(method["required_parameters"])
    documented = set(k.arg for k in call.keywords)

    missing = expected - documented
    unexpected = documented - expected

    # Store evidence in the structured result
    result["expected_parameters"] = sorted(expected)
    result["documented_parameters"] = sorted(documented)
    result["missing_parameters"] = sorted(missing)
    result["unexpected_parameters"] = sorted(unexpected)

    result["source_reference"] = {
        "file": "sdk_manifest.json",
        "version": version,
        "method": method_name
    }

    # Assign the audit status
    if missing or unexpected:
        result["status"] = "DISCREPANCY"
        result["reason"] = "Method signature mismatch"
    else:
        result["status"] = "VALID"
        result["reason"] = "Parameters match SDK manifest"

    return result


# Audit all documentation snippets
results = [audit_snippet(snippet) for snippet in snippets]

# Calculate summary statistics
counts = Counter(result["status"] for result in results)

report = {
    "sdk_name": manifest["sdk_name"],
    "summary": {
        "total_snippets": len(results),
        "valid": counts["VALID"],
        "discrepancies": counts["DISCREPANCY"],
        "human_review": counts["HUMAN_REVIEW"]
    },
    "results": results
}

# Save the structured JSON report
with open("audit_report.json", "w") as file:
    json.dump(report, file, indent=4)

print("Audit completed successfully!")
print(json.dumps(report["summary"], indent=4))
print("Report saved to audit_report.json")
