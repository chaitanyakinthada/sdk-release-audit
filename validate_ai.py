
import json
import ast

# Load SDK manifest
with open("sdk_manifest.json", "r", encoding="utf-8") as file:
    manifest = json.load(file)

# Load AI-generated results
with open("enriched_report.json", "r", encoding="utf-8") as file:
    report = json.load(file)


# Extract method name and argument values
def parse_call(code):

    tree = ast.parse(code, mode="eval")
    call = tree.body

    if not isinstance(call, ast.Call):
        raise ValueError("Not a function call")

    if not isinstance(call.func, ast.Name):
        raise ValueError("Unsupported method format")

    if call.args:
        raise ValueError("Unsupported positional arguments")

    parameters = {}

    for keyword in call.keywords:

        if keyword.arg is None:
            raise ValueError("Unsupported keyword expansion")

        if keyword.arg in parameters:
            raise ValueError("Duplicate parameter")

        parameters[keyword.arg] = ast.dump(keyword.value)

    return call.func.id, parameters


# Validate the AI suggestion
def validate_correction(issue):

    analysis = issue.get("ai_analysis")

    if not isinstance(analysis, dict):
        return "HUMAN_REVIEW", "No AI correction available"

    suggested_code = analysis.get("suggested_code")

    if not isinstance(suggested_code, str) or not suggested_code.strip():
        return "HUMAN_REVIEW", "No suggested correction"

    try:
        original_method, original_params = parse_call(
            issue["original_code"]
        )

        suggested_method, suggested_params = parse_call(
            suggested_code
        )

    except (SyntaxError, ValueError) as error:
        return "REJECTED", str(error)

    # Guardrail 1: Preserve method name
    if original_method != suggested_method:
        return "REJECTED", "Method name was changed"

    # Retrieve SDK version and method dynamically
    version = issue["sdk_version"]

    method = (
        manifest["versions"]
        .get(version, {})
        .get(original_method)
    )

    if method is None:
        return "HUMAN_REVIEW", "Unknown method or version"

    expected = set(method["required_parameters"])

    # Guardrail 2: Validate expected parameters
    if set(suggested_params) != expected:
        return "REJECTED", "Parameters do not match SDK manifest"

    # Guardrail 3: Preserve existing argument values
    shared = set(original_params) & set(suggested_params)

    for name in shared:
        if original_params[name] != suggested_params[name]:
            return "REJECTED", "Original value changed: " + name

    # Identify renamed parameters
    removed = set(original_params) - set(suggested_params)
    added = set(suggested_params) - set(original_params)

    # Support only single-parameter renaming
    if len(removed) != 1 or len(added) != 1:
        return "HUMAN_REVIEW", "Ambiguous parameter mapping"

    old_name = next(iter(removed))
    new_name = next(iter(added))

    # Guardrail 4: Preserve renamed argument value
    if original_params[old_name] != suggested_params[new_name]:
        return "REJECTED", "Renamed parameter value changed"

    # Guardrail 5: Preserve argument evaluation order
    original_order = [
        new_name if name == old_name else name
        for name in original_params
    ]

    if original_order != list(suggested_params):
        return "HUMAN_REVIEW", "Argument order changed"

    return "PASSED", "Automated validation passed"


# Process the existing enriched report
for issue in report["results"]:

    if issue["status"] == "DISCREPANCY":

        status, reason = validate_correction(issue)

        issue["validation"] = {
            "status": status,
            "reason": reason
        }

        issue["requires_human_review"] = True

        print(issue["snippet_id"], status, reason)

    else:

        issue["validation"] = {
            "status": "NOT_APPLICABLE",
            "reason": "No AI correction to validate"
        }


# Save the final validated report
with open("validated_report.json", "w", encoding="utf-8") as file:
    json.dump(report, file, indent=4)

print("Validated report saved successfully!")
