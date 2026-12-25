
import json
import tempfile
import subprocess

from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from audit_db import (
    init_db,
    save_audit,
    list_audits,
    get_audit,
    save_review
)

from run_audit import run_pipeline, validate_inputs
from extract_snippets import extract_snippets


app = FastAPI(
    title="SDKGuard API",
    description="SDK Documentation Release Audit Platform",
    version="0.1.0"
)

init_db()

MAX_FILE_SIZE = 1024 * 1024
MAX_SNIPPETS = 80


# Application information
@app.get("/")
def home():

    return {
        "application": "SDKGuard",
        "version": "0.1.0",
        "status": "running"
    }


# Backend health check
@app.get("/health")
def health():

    return {
        "status": "healthy"
    }


# Read and limit uploaded files
def read_upload(upload):

    data = upload.file.read(MAX_FILE_SIZE + 1)

    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File exceeds the 1 MB limit"
        )

    return data


# Customer audit endpoint
@app.post("/api/audits")
def create_audit(
    manifest: UploadFile = File(...),
    documentation: UploadFile = File(...),
    
    sdk_version: str = Form("")
):

    try:

        manifest_data = json.loads(
            read_upload(manifest).decode("utf-8-sig")
        )

        documentation_data = read_upload(
            documentation
        ).decode("utf-8-sig")

        filename = Path(
            (documentation.filename or "")
            .replace("\\", "/")
        ).name

        # Temporary workspace for uploaded files
        with tempfile.TemporaryDirectory() as directory:

            temp_dir = Path(directory)

            manifest_path = temp_dir / "manifest.json"
            snippets_path = temp_dir / "snippets.json"

            # Support Markdown documentation
            if filename.lower().endswith(".md"):

                if not sdk_version.strip():
                    raise HTTPException(
                        status_code=400,
                        detail="SDK version is required for Markdown"
                    )

                docs_path = temp_dir / "documentation.md"

                docs_path.write_text(
                    documentation_data,
                    encoding="utf-8"
                )

                snippets = extract_snippets(
                    docs_path,
                    sdk_version
                )

                for snippet in snippets:
                    snippet["documentation_reference"]["file"] = filename

            # Support previously normalized JSON snippets
            elif filename.lower().endswith(".json"):

                snippets = json.loads(documentation_data)

            else:

                raise HTTPException(
                    status_code=400,
                    detail="Only Markdown and JSON are supported"
                )

            validate_inputs(manifest_data, snippets)

            if len(snippets) > MAX_SNIPPETS:

                raise HTTPException(
                    status_code=400,
                    detail="Maximum 80 snippets per audit"
                )

            # Save normalized inputs
            manifest_path.write_text(
                json.dumps(manifest_data),
                encoding="utf-8"
            )

            snippets_path.write_text(
                json.dumps(snippets),
                encoding="utf-8"
            )

            # Execute our existing audit pipeline
            audit_dir = run_pipeline(
                manifest_path,
                snippets_path
            )

            # Retrieve final audit report
            report_path = audit_dir / "validated_report.json"

            report = json.loads(
                report_path.read_text(encoding="utf-8")
            )

            # Save completed audit in SQLite
            save_audit(audit_dir.name, report)

            return {
                "audit_id": audit_dir.name,
                "status": "completed",
                "report": report
            }

    except ValueError:

        raise HTTPException(
            status_code=400,
            detail="Invalid manifest or documentation input"
        )

    except (OSError, subprocess.CalledProcessError):

        raise HTTPException(
            status_code=500,
            detail="Audit processing failed"
        )

@app.get("/api/audits")
def audit_history():

    return list_audits()


@app.get("/api/audits/{audit_id}")
def audit_details(audit_id: str):

    audit = get_audit(audit_id)

    if audit is None:

        raise HTTPException(
            status_code=404,
            detail="Audit not found"
        )

    return audit

@app.post("/api/audits/{audit_id}/reviews/{snippet_id}")
def review_snippet(
    audit_id: str,
    snippet_id: str,
    decision: str = Form(...)
):

    try:

        return save_review(
            audit_id,
            snippet_id,
            decision
        )

    except KeyError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e)
        )

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )