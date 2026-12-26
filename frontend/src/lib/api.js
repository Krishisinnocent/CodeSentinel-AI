// Single place that talks to the FastAPI backend.
const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000/api/v1";

async function request(path, options = {}) {
  let res;
  try {
    res = await fetch(`${BASE}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...options,
    });
  } catch {
    throw new Error("Cannot reach the server. Is the backend running on port 8000?");
  }

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    // FastAPI: `detail` is a string for HTTPException, an array for 422 validation errors
    const detail = Array.isArray(body.detail)
      ? body.detail.map((d) => d.msg).join(", ")
      : body.detail;
    const err = new Error(detail || `Request failed (${res.status})`);
    err.status = res.status;
    throw err;
  }

  return res.status === 204 ? null : res.json();
}

export const api = {
  cancelAnalysis: (id) => request(`/analyses/${id}/cancel`, {method:'POST'}),
  getStructure: (id) => request(`/analyses/${id}/structure`),
  reviewFinding: (id, agent) => request(`/findings/${id}/agents/${agent}`, {method:'POST'}),
  getReview: (id) => request(`/analyses/${id}/review`),
  startReview: (id) => request(`/analyses/${id}/review`, { method: 'POST' }),
  listRepositories: () => request("/repositories"),
  getRepository: (id) => request(`/repositories/${id}`),
  createRepository: (data) =>
    request("/repositories", { method: "POST", body: JSON.stringify(data) }),
  deleteRepository: (id) => request(`/repositories/${id}`, { method: "DELETE" }),

  listAnalyses: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/analyses${qs ? `?${qs}` : ""}`);
  },
  getAnalysis: (id) => request(`/analyses/${id}`),
  getAnalysisFindings: (id, params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/analyses/${id}/findings${qs ? `?${qs}` : ""}`);
  },
  listFindings: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/findings${qs ? `?${qs}` : ""}`);
  },
  createAnalysis: (repositoryId) =>
    request("/analyses", {
      method: "POST",
      body: JSON.stringify({ repository_id: repositoryId }),
    }),
};

// "https://github.com/owner/repo(.git)" -> { owner, name }
export function parseGithubUrl(url) {
  const m = url.trim().match(/^https:\/\/github\.com\/([^/]+)\/([^/]+?)(?:\.git)?\/?$/);
  return m ? { owner: m[1], name: m[2] } : null;
}

// SQLite returns UTC timestamps without a timezone suffix
export function parseUtc(iso) {
  if (!iso) return null;
  return new Date(/(Z|[+-]\d\d:?\d\d)$/.test(iso) ? iso : `${iso}Z`);
}

export function timeAgo(iso) {
  if (!iso) return "—";
  const s = Math.max(0, (Date.now() - parseUtc(iso).getTime()) / 1000);
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)} min ago`;
  if (s < 86400) return `${Math.floor(s / 3600)} hr ago`;
  return `${Math.floor(s / 86400)} d ago`;
}

export function formatDate(iso) {
  const d = parseUtc(iso);
  return d
    ? d.toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })
    : "—";
}

export function formatDuration(startIso, endIso) {
  const a = parseUtc(startIso);
  const b = parseUtc(endIso);
  if (!a || !b) return "—";
  const secs = Math.max(0, Math.round((b - a) / 1000));
  return secs < 60 ? `${secs}s` : `${Math.floor(secs / 60)}m ${secs % 60}s`;
}

/* ---------- findings ---------- */

const SEVERITY_LABELS = {
  critical: "Critical",
  high: "High",
  medium: "Medium",
  low: "Low",
  info: "Info",
};

// Backend finding -> shape the Findings page renders
export function toFinding(f) {
  const lastPart = (f.rule_id || "").split(".").pop() || f.rule_id || "Finding";
  const title = lastPart
    .replace(/[-_]+/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());

  return {
    id: f.id,
    analysisId: f.analysis_id,
    title,
    description: f.message,
    file: f.file_path,
    line: f.line_start,
    lineEnd: f.line_end,
    severity: SEVERITY_LABELS[(f.severity || "").toLowerCase()] || "Low",
    category: f.category || f.tool,
    snippet: f.code_snippet,
    rule: f.rule_id,
    status: "Open", // the backend has no review status yet
  };
}

export function countBySeverity(findings) {
  const c = { critical: 0, high: 0, medium: 0, low: 0 };
  findings.forEach((f) => {
    const k = (f.severity || "").toLowerCase();
    if (k in c) c[k] += 1;
  });
  return c;
}

/* ---------- reports (one report = one analysis) ---------- */

// Joins analyses with their repository and findings. Newest first.
export function buildReports(analyses, repositories, findings) {
  const repoById = Object.fromEntries(repositories.map((r) => [r.id, r]));
  const byAnalysis = {};
  findings.forEach((f) => {
    (byAnalysis[f.analysis_id] ||= []).push(f);
  });

  return [...analyses]
    .sort((a, b) => b.id - a.id)
    .map((a) => {
      const repo = repoById[a.repository_id];
      const list = byAnalysis[a.id] || [];
      const counts = countBySeverity(list);
      return {
        id: a.id,
        repositoryId: a.repository_id,
        repository: repo ? repo.name : `Repository #${a.repository_id}`,
        branch: repo ? repo.branch : "—",
        status: a.status,
        score: a.score, // null until the analysis reports one
        findings: list.length,
        ...counts,
        duration: formatDuration(a.started_at, a.completed_at),
        at: a.completed_at || a.started_at || null,
        date: formatDate(a.completed_at || a.started_at),
        topFinding: [...list].sort(
          (x, y) => severityRank(x.severity) - severityRank(y.severity)
        )[0],
      };
    });
}

export function severityRank(sev) {
  return ["critical", "high", "medium", "low", "info"].indexOf((sev || "").toLowerCase());
}
