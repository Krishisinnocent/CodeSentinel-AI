export const repositories = [
  { id: "1", name: "codesentinel-api", description: "FastAPI backend and analysis services", language: "Python", branch: "main", score: 92, security: 94, quality: 91, files: 184, lastAnalyzed: "12 min ago", status: "Healthy", initials: "CS" },
  { id: "2", name: "frontend-dashboard", description: "CodeSentinel web application", language: "TypeScript", branch: "main", score: 84, security: 87, quality: 81, files: 243, lastAnalyzed: "2 hours ago", status: "Healthy", initials: "FD" },
  { id: "3", name: "resume-analyzer", description: "AI-powered resume analysis platform", language: "React", branch: "develop", score: 78, security: 76, quality: 81, files: 156, lastAnalyzed: "Yesterday", status: "Attention", initials: "RA" },
];

export const analyses = [
  { id: "1", repository: "codesentinel-api", branch: "main", language: "Python", files: 243, startedAt: "2 min ago", analysisId: "CS-2026-0920-018" },
  { id: "2", repository: "frontend-dashboard", branch: "main", language: "TypeScript", files: 187, startedAt: "2 hours ago", analysisId: "CS-2026-0920-017" },
  { id: "3", repository: "resume-analyzer", branch: "develop", language: "React", files: 156, startedAt: "Yesterday", analysisId: "CS-2026-0919-016" },
];

export const reports = [
  { id: "1", repository: "codesentinel-api", branch: "main", score: 84, findings: 12, critical: 1, high: 2, medium: 2, low: 1, files: 243, duration: "2m 41s", date: "Sep 20, 2026", status: "Completed" },
  { id: "2", repository: "frontend-dashboard", branch: "main", score: 81, findings: 16, critical: 0, high: 4, medium: 7, low: 5, files: 187, duration: "1m 58s", date: "Sep 18, 2026", status: "Completed" },
  { id: "3", repository: "resume-analyzer", branch: "develop", score: 78, findings: 21, critical: 1, high: 5, medium: 9, low: 6, files: 156, duration: "1m 32s", date: "Sep 16, 2026", status: "Completed" },
  { id: "4", repository: "codesentinel-api", branch: "main", score: 76, findings: 18, critical: 2, high: 4, medium: 7, low: 5, files: 238, duration: "2m 36s", date: "Sep 12, 2026", status: "Completed" },
];