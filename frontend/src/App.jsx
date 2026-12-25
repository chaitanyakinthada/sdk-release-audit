
import { useState, useEffect } from "react";

function App() {

  const [manifest, setManifest] = useState(null)
  const [documentation, setDocumentation] = useState(null)
  const [version, setVersion] = useState('2.0')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [filter, setFilter] = useState('ALL')
  const [history, setHistory] = useState([]);
  const [historyError, setHistoryError] = useState("");
  const [openingAudit, setOpeningAudit] = useState(false);
  const [reviewing, setReviewing] = useState(false);
  const [reviewError, setReviewError] = useState("");

  async function runAudit(event) {

    event.preventDefault()

    setLoading(true)
    setError('')
    setResult(null)
    setFilter('ALL')
    setReviewError("");

    const formData = new FormData()

    formData.append('manifest', manifest)
    formData.append('documentation', documentation)
    formData.append('sdk_version', version)

    try {

      const response = await fetch('/api/audits', {
        method: 'POST',
        body: formData
      })

      const data = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : 'Audit request failed'
        )
      }

      setResult(data)

    } catch (err) {

      setError(err.message)

    } finally {

      setLoading(false)

    }
  }

  const report = result?.report

  const filteredResults = report?.results.filter(
    issue => filter === 'ALL' || issue.status === filter
  )

  useEffect(() => {
  const controller = new AbortController();

  async function loadHistory() {
    try {
      const response = await fetch("/api/audits", {
        signal: controller.signal
      });

      if (!response.ok) {
        throw new Error("Failed to retrieve audit history");
      }

      const data = await response.json();
      setHistory(data);
      setHistoryError("");
    } catch (err) {
      if (err.name !== "AbortError") {
        setHistoryError(err.message);
      }
    }
  }

  loadHistory();

  return () => controller.abort();
}, [result?.audit_id]);
  async function openAudit(auditId) {
    setOpeningAudit(true);
    setHistoryError("");
    setReviewError("");

    try {
      const response = await fetch(
        `/api/audits/${auditId}`
      );

      if (!response.ok) {
        throw new Error("Unable to open audit report");
      }

      const data = await response.json();

      setResult(data);
      setFilter("ALL");

    } catch (err) {
      setHistoryError(err.message);
    } finally {
      setOpeningAudit(false);
    }
  }

  async function submitReview(snippetId, decision) {

    setReviewing(true);
    setReviewError("");

    try {

      const formData = new FormData();

      formData.append("decision", decision);

      const response = await fetch(
        `/api/audits/${result.audit_id}/reviews/${snippetId}`,
        {
          method: "POST",
          body: formData
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Review request failed"
        );
      }

      setResult(data);

    } catch (err) {

      setReviewError(err.message);

    } finally {

      setReviewing(false);

    }
  }

  function exportReport() {

    if (!result) return;

    const report = result.report;

    function escapeHtml(value) {
      return String(value ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
    }

    const findings = report.results.map(issue => `

      <section class="finding">

        <h2>
          ${escapeHtml(issue.snippet_id)} —
          ${escapeHtml(issue.method || "Documentation example")}
        </h2>

        <p class="status ${escapeHtml(issue.status)}">
          ${escapeHtml(issue.status)}
        </p>

        <p>
          <strong>SDK Version:</strong>
          ${escapeHtml(issue.sdk_version)}
        </p>

        <p>
          <strong>Documentation:</strong>
          ${escapeHtml(
            issue.documentation_reference?.file || "Unknown"
          )}
          — Lines
          ${escapeHtml(issue.documentation_reference?.start_line)}
          -
          ${escapeHtml(issue.documentation_reference?.end_line)}
        </p>

        <h3>Original Code</h3>

        <pre>${escapeHtml(issue.original_code)}</pre>

        <p>
          <strong>Finding:</strong>
          ${escapeHtml(issue.reason)}
        </p>

        ${issue.ai_analysis?.explanation ? `
          <h3>Explanation</h3>
          <p>${escapeHtml(issue.ai_analysis.explanation)}</p>
        ` : ""}

        ${issue.validation?.status === "PASSED" &&
          issue.ai_analysis?.suggested_code ? `

          <h3>Suggested Correction</h3>

          <pre class="corrected">${escapeHtml(
            issue.ai_analysis.suggested_code
          )}</pre>

        ` : ""}

        <p>
          <strong>Automated Validation:</strong>
          ${escapeHtml(
            issue.validation?.status || "NOT_APPLICABLE"
          )}
        </p>

        <p>
          <strong>Human Review:</strong>
          ${escapeHtml(
            issue.human_review?.status ||
            (issue.validation?.status === "PASSED"
              ? "PENDING"
              : issue.status === "VALID"
                ? "NOT_APPLICABLE"
                : "MANUAL REVIEW REQUIRED")
          )}
        </p>

        ${issue.human_review?.reviewed_at ? `
          <p>
            <strong>Reviewed At:</strong>
            ${escapeHtml(issue.human_review.reviewed_at)}
          </p>
        ` : ""}

      </section>

    `).join("");

    const html = `
  <!DOCTYPE html>
  <html lang="en">

  <head>

    <meta charset="UTF-8">

    <meta name="viewport"
          content="width=device-width, initial-scale=1.0">

    <title>SDKGuard Audit Report</title>

    <style>

      * {
        box-sizing: border-box;
      }

      body {
        font-family: Arial, sans-serif;
        background: #f1f5f9;
        color: #1e293b;
        max-width: 1100px;
        margin: 30px auto;
        padding: 20px;
        line-height: 1.6;
      }

      header {
        background: #0f172a;
        color: white;
        padding: 30px;
        border-radius: 12px;
      }

      header h1 {
        margin: 0;
        font-size: 32px;
      }

      .summary {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 16px;
        margin: 25px 0;
      }

      .stat {
        background: white;
        border: 1px solid #cbd5e1;
        border-radius: 10px;
        padding: 20px;
      }

      .stat strong {
        display: block;
        font-size: 32px;
      }

      .stat.VALID strong, .status.VALID {
        color: #15803d;
      }

      .stat.DISCREPANCY strong, .status.DISCREPANCY {
        color: #dc2626;
      }

      .stat.HUMAN_REVIEW strong, .status.HUMAN_REVIEW {
        color: #b45309;
      }

      .finding {
        background: white;
        padding: 25px;
        border: 1px solid #cbd5e1;
        border-radius: 10px;
        margin: 20px 0;
      }

      .status {
        font-weight: bold;
      }

      pre {
        background: #f1f5f9;
        border-radius: 6px;
        padding: 15px;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
        font-size: 14px;
      }

      pre.corrected {
        background: #dcfce7;
        color: #166534;
      }

      footer {
        text-align: center;
        color: #64748b;
        padding: 25px;
        font-size: 13px;
      }

      @media (min-width: 750px) {
        .summary {
          grid-template-columns: repeat(4, 1fr);
        }
      }

      @media print {
        body {
          background: white;
          margin: 0;
          padding: 0;
        }

        header {
          background: white;
          color: #0f172a;
          border: 1px solid #cbd5e1;
        }

        h2, h3 {
          break-after: avoid;
        }

        .stat, pre {
          break-inside: avoid;
        }
      }

    </style>

  </head>

  <body>

    <header>
      <h1>SDKGuard</h1>
      <p>SDK Documentation Release Audit Report</p>
    </header>

    <h2>${escapeHtml(report.sdk_name)}</h2>

    <p>
      <strong>Audit ID:</strong>
      ${escapeHtml(result.audit_id)}
    </p>

    <p>
      <strong>Report Generated:</strong>
      ${escapeHtml(new Date().toLocaleString())}
    </p>

    <div class="summary">

      <div class="stat">
        Total Snippets
        <strong>
          ${escapeHtml(report.summary.total_snippets)}
        </strong>
      </div>

      <div class="stat VALID">
        Valid
        <strong>
          ${escapeHtml(report.summary.valid)}
        </strong>
      </div>

      <div class="stat DISCREPANCY">
        Discrepancies
        <strong>
          ${escapeHtml(report.summary.discrepancies)}
        </strong>
      </div>

      <div class="stat HUMAN_REVIEW">
        Human Review
        <strong>
          ${escapeHtml(report.summary.human_review)}
        </strong>
      </div>

    </div>

    <h2>Detailed Audit Findings</h2>

    ${findings}

    <footer>
      Generated by SDKGuard —
      SDK Documentation Release Audit
    </footer>

  </body>

  </html>
  `;

    const blob = new Blob(
      [html],
      { type: "text/html;charset=utf-8" }
    );

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;

    link.download = `sdkguard-${result.audit_id}.html`;

    document.body.appendChild(link);

    link.click();

    link.remove();

    setTimeout(() => URL.revokeObjectURL(url), 1000);

  }

  return (
    <main className="dashboard">

      <header>
        <h1>SDKGuard</h1>
        <p>SDK Documentation Release Audit</p>
      </header>

      <section className="panel">

        <h2>New audit</h2>

        <form onSubmit={runAudit}>

          <div className="uploads">

            <label>
              SDK Manifest
              <input
                type="file"
                accept=".json"
                required
                onChange={e => setManifest(e.target.files[0])}
              />
            </label>

            <label>
              Documentation
              <input
                type="file"
                accept=".md,.json"
                required
                onChange={e => setDocumentation(e.target.files[0])}
              />
            </label>

          </div>

          <label>
            Default SDK version
            <input
              type="text"
              value={version}
              onChange={e => setVersion(e.target.value)}
            />
          </label>

          <button type="submit" disabled={loading || openingAudit || reviewing}>
            {loading ? 'Running audit...' : 'Run SDK Audit'}
          </button>

        </form>

        {error && <p className="error">{error}</p>}

        {loading && (
          <p>Analyzing documentation and validating corrections...</p>
        )}

        </section>

      <section className="audit-history">

        <h2>Audit History</h2>

        {historyError && (
          <p className="error">{historyError}</p>
        )}

        {history.length === 0 ? (
          <p>No previous audits found.</p>
        ) : (
          <div style={{ overflowX: "auto" }}>

            <table className="history-table">

              <thead>
                <tr>
                  <th>SDK Name</th>
                  <th>Created At</th>
                  <th>Snippets</th>
                  <th>Valid</th>
                  <th>Discrepancies</th>
                  <th>Human Review</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>

                {history.map(audit => (
                  <tr key={audit.audit_id}>

                    <td>{audit.sdk_name}</td>
                    <td>{audit.created_at}</td>
                    <td>{audit.total_snippets}</td>
                    <td>{audit.valid}</td>
                    <td>{audit.discrepancies}</td>
                    <td>{audit.human_review}</td>

                    <td>
                      <button
                        type="button"
                        disabled={loading || openingAudit || reviewing}
                        onClick={() => openAudit(audit.audit_id)}
                      >
                        View Report
                      </button>
                    </td>

                  </tr>
                ))}

              </tbody>

            </table>

          </div>
        )}

      </section>

      {report && (

        <section className="panel">

          <h2>{report.sdk_name} — Audit results</h2>

          <p className="muted">Audit ID: {result.audit_id}</p>
          <button
            type="button"
            className="export-button"
            disabled={loading || openingAudit || reviewing}
            onClick={exportReport}
          >
            Export HTML Report
          </button>
          {reviewError && (
            <p className="error">{reviewError}</p>
          )}
          <div className="stats">

            <div>
              <span>Total snippets</span>
              <strong>{report.summary.total_snippets}</strong>
            </div>

            <div className="valid">
              <span>Valid</span>
              <strong>{report.summary.valid}</strong>
            </div>

            <div className="discrepancy">
              <span>Discrepancies</span>
              <strong>{report.summary.discrepancies}</strong>
            </div>

            <div className="review">
              <span>Human review</span>
              <strong>{report.summary.human_review}</strong>
            </div>

          </div>

          <label>
            Filter results
            <select
              value={filter}
              onChange={e => setFilter(e.target.value)}
            >
              <option value="ALL">All snippets</option>
              <option value="VALID">Valid</option>
              <option value="DISCREPANCY">Discrepancies</option>
              <option value="HUMAN_REVIEW">Human review</option>
            </select>
          </label>

          {filteredResults.map(issue => (

            <article className="finding" key={issue.snippet_id}>

              <h3>
                {issue.snippet_id} — {issue.method || 'Documentation example'}
              </h3>

              <span className={`badge ${issue.status}`}>
                {issue.status.replaceAll('_', ' ')}
              </span>

              <p>SDK version: {issue.sdk_version}</p>

              {issue.documentation_reference && (
                <p className="muted">
                  {issue.documentation_reference.file}
                  {' · Lines '}
                  {issue.documentation_reference.start_line}
                  {'–'}
                  {issue.documentation_reference.end_line}
                </p>
              )}

              <h4>Original code</h4>
              <pre>{issue.original_code}</pre>

              <p>{issue.reason}</p>

              {issue.ai_analysis && (
                <p>{issue.ai_analysis.explanation}</p>
              )}

              {issue.validation?.status === 'PASSED' && (
                <>
                  <h4>Suggested correction</h4>

                  <pre className="corrected">
                    {issue.ai_analysis?.suggested_code}
                  </pre>

                  <p className="valid">
                    Automated validation passed.
                  </p>

                  <div className="review-section">

                    <h4>Human Review</h4>

                    <p>
                      Status:{" "}
                      <strong
                        className={`review-status ${
                          issue.human_review?.status || "PENDING"
                        }`}
                      >
                        {issue.human_review?.status || "PENDING"}
                      </strong>
                    </p>

                    {issue.human_review?.reviewed_at && (
                      <p className="muted">
                        Reviewed at: {issue.human_review.reviewed_at}
                      </p>
                    )}

                    <div className="review-actions">

                      <button
                        type="button"
                        className="approve-button"
                        disabled={reviewing || loading || openingAudit}
                        onClick={() =>
                          submitReview(issue.snippet_id, "APPROVED")
                        }
                      >
                        Approve
                      </button>

                      <button
                        type="button"
                        className="reject-button"
                        disabled={reviewing || loading || openingAudit}
                        onClick={() =>
                          submitReview(issue.snippet_id, "REJECTED")
                        }
                      >
                        Reject
                      </button>

                    </div>

                  </div>
                </>
              )}

              {issue.status === 'DISCREPANCY' &&
                issue.validation?.status !== 'PASSED' && (
                  <p className="error">
                    Correction not validated. Human review required.
                  </p>
              )}

            </article>

          ))}

        </section>

      )}

    </main>
  )
}

export default App
