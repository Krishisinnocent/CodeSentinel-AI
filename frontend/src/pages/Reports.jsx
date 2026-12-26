import {
  ArrowUpRight,
  BarChart3,
  Bell,
  CheckCircle2,
  ChevronDown,
  Clock3,
  Download,
  FileCode2,
  FileText,
  FolderGit2,
  LayoutDashboard,
  Menu,
  MoreHorizontal,
  Search,
  Settings,
  Shield,
  ShieldAlert,
  Sparkles,
  TrendingUp,
  X,
  Zap,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, Navigate, useParams } from "react-router-dom";
import { api, buildReports } from "../lib/api";


function SidebarItem({
  icon,
  label,
  active = false,
}) {
  const routes = {
    Dashboard: "/dashboard",
    Repositories: "/repositories",
    Analyses: "/analysis/1",
    Findings: "/findings",
    Reports: "/reports",
    Settings: "/settings",
  };

  return (
    <Link
      to={routes[label] || "#"}
      className={`flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-xs transition ${
        active
          ? "bg-cyan-400/10 text-cyan-300"
          : "text-gray-500 hover:bg-white/[0.04] hover:text-gray-200"
      }`}
    >
      <span className="[&_svg]:h-4 [&_svg]:w-4">{icon}</span>
      {label}
    </Link>
  );
}

function ScoreRing({
  score,
  size = 150,
}) {
  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - ((score ?? 0) / 100) * circumference;

  return (
    <div
      className="relative flex items-center justify-center"
      style={{ width: size, height: size }}
    >
      <svg
        width={size}
        height={size}
        viewBox="0 0 120 120"
        className="-rotate-90"
      >
        <circle
          cx="60"
          cy="60"
          r={radius}
          fill="none"
          stroke="rgba(255,255,255,0.06)"
          strokeWidth="8"
        />

        <circle
          cx="60"
          cy="60"
          r={radius}
          fill="none"
          stroke="#22d3ee"
          strokeWidth="8"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
        />
      </svg>

      <div className="absolute text-center">
        <div className="text-3xl font-semibold text-white">{score ?? "—"}</div>
        <div className="text-[10px] uppercase tracking-widest text-gray-500">
          Score
        </div>
      </div>
    </div>
  );
}

export default function ReportsPage() {

  const { id } = useParams();
  const [mobileOpen, setMobileOpen] = useState(false);

  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // One report = one analysis, joined with its repository and findings
  useEffect(() => {
    let cancelled = false;
    Promise.all([api.listAnalyses(), api.listRepositories(), api.listFindings()])
      .then(([analyses, repos, findings]) => {
        if (!cancelled) setReports(buildReports(analyses, repos, findings));
      })
      .catch((e) => !cancelled && setError(e.message))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#05070a] text-sm text-gray-500">
        Loading reports...
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#05070a] text-white">
        <p className="text-lg font-semibold">Could not load reports</p>
        <p className="mt-2 text-xs text-gray-500">{error}</p>
        <Link to="/dashboard" className="mt-4 text-sm text-cyan-400">
          Back to dashboard
        </Link>
      </div>
    );
  }

  if (reports.length === 0) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#05070a] text-white">
        <p className="text-lg font-semibold">No reports yet</p>
        <p className="mt-2 text-xs text-gray-500">
          Reports appear here once you run an analysis.
        </p>
        <Link to="/repositories" className="mt-4 text-sm text-cyan-400">
          Go to repositories
        </Link>
      </div>
    );
  }

  // /reports with no id -> latest report
  if (!id) {
    const latest = reports.find((r) => r.status === "completed") || reports[0];
    return <Navigate to={`/reports/${latest.id}`} replace />;
  }

  const selectedReport = reports.find((r) => String(r.id) === id);

  if (!selectedReport) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#05070a] text-white">
        <p className="text-lg font-semibold">Report not found</p>
        <Link to="/reports" className="mt-4 text-sm text-cyan-400">
          Go to latest report
        </Link>
      </div>
    );
  }

  const severityTotal =
    selectedReport.critical + selectedReport.high +
    selectedReport.medium + selectedReport.low || 1;

  const scoreColor = (score) =>
    score == null
      ? "text-gray-500"
      : score >= 85
        ? "text-emerald-400"
        : score >= 75
          ? "text-yellow-300"
          : "text-red-400";

  const risk = selectedReport.critical
    ? { label: "Critical", text: "text-red-400", box: "border-red-400/20 bg-red-400/10" }
    : selectedReport.high
      ? { label: "High", text: "text-orange-400", box: "border-orange-400/20 bg-orange-400/10" }
      : selectedReport.medium
        ? { label: "Moderate", text: "text-yellow-300", box: "border-yellow-400/20 bg-yellow-400/10" }
        : selectedReport.low
          ? { label: "Low", text: "text-blue-400", box: "border-blue-400/20 bg-blue-400/10" }
          : { label: "None", text: "text-emerald-400", box: "border-emerald-400/20 bg-emerald-400/10" };

  const priority = selectedReport.critical
    ? "Critical issues"
    : selectedReport.high
      ? "High-severity issues"
      : selectedReport.findings
        ? "Code quality"
        : "None";

  const top = selectedReport.topFinding;

  const standing =
    selectedReport.score == null
      ? "Awaiting score"
      : selectedReport.score >= 85
        ? "Good standing"
        : selectedReport.score >= 75
          ? "Fair standing"
          : "Needs attention";

  // change vs. the previous scored report of the same repository
  const previous = reports.find(
    (r) =>
      r.repositoryId === selectedReport.repositoryId &&
      r.id < selectedReport.id &&
      r.score != null
  );
  const delta =
    selectedReport.score != null && previous ? selectedReport.score - previous.score : null;

  // trend between the two newest scored reports
  const scored = reports.filter((r) => r.score != null);
  const trend =
    scored.length < 2
      ? { label: "Not enough data", text: "text-gray-500" }
      : scored[0].score > scored[1].score
        ? { label: "Improving", text: "text-emerald-400" }
        : scored[0].score < scored[1].score
          ? { label: "Declining", text: "text-red-400" }
          : { label: "Stable", text: "text-gray-300" };

  const statusStyle =
    selectedReport.status === "completed"
      ? "border-emerald-400/20 bg-emerald-400/10 text-emerald-400"
      : selectedReport.status === "failed"
        ? "border-red-400/20 bg-red-400/10 text-red-400"
        : "border-cyan-400/20 bg-cyan-400/10 text-cyan-300";

  const severityData = [
    { label: "Critical", value: selectedReport.critical, color: "bg-red-500" },
    { label: "High", value: selectedReport.high, color: "bg-orange-400" },
    { label: "Medium", value: selectedReport.medium, color: "bg-yellow-400" },
    { label: "Low", value: selectedReport.low, color: "bg-blue-400" },
  ];

  return (
    <div className="min-h-screen bg-[#05070a] text-white">
      {/* Mobile overlay */}
      {mobileOpen && (
        <button
          onClick={() => setMobileOpen(false)}
          className="fixed inset-0 z-40 bg-black/60 lg:hidden"
          aria-label="Close menu"
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed left-0 top-0 z-50 flex h-screen w-[274px] flex-col border-r border-white/[0.07] bg-[#070a0e] transition-transform duration-300 lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Logo */}
        <div className="flex h-[86px] items-center border-b border-white/[0.06] px-6">
          <Link to="/dashboard" className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-cyan-400/30 bg-cyan-400/10">
              <Shield className="h-5 w-5 text-cyan-400" />
            </div>

            <span className="text-[17px] font-semibold tracking-tight">
              Code<span className="text-cyan-400">Sentinel</span>
            </span>
          </Link>

          <button
            onClick={() => setMobileOpen(false)}
            className="ml-auto text-gray-500 lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Navigation */}
        <div className="flex-1 px-4 py-7">
          <p className="mb-4 px-3 text-[10px] font-medium uppercase tracking-[0.2em] text-gray-600">
            Overview
          </p>

          <div className="space-y-1">
            <SidebarItem
              icon={<LayoutDashboard />}
              label="Dashboard"
            />
          </div>

          <p className="mb-4 mt-8 px-3 text-[10px] font-medium uppercase tracking-[0.2em] text-gray-600">
            Workspace
          </p>

          <div className="space-y-1">
            <SidebarItem
              icon={<FolderGit2 />}
              label="Repositories"
            />
            <SidebarItem
              icon={<Zap />}
              label="Analyses"
            />
            <SidebarItem
              icon={<ShieldAlert />}
              label="Findings"
            />
            <SidebarItem
              icon={<FileText />}
              label="Reports"
              active
            />
          </div>

          <p className="mb-4 mt-8 px-3 text-[10px] font-medium uppercase tracking-[0.2em] text-gray-600">
            System
          </p>

          <SidebarItem
            icon={<Settings />}
            label="Settings"
          />
        </div>

        {/* AI Engine */}
        <div className="border-t border-white/[0.06] p-4">
          <div className="rounded-xl border border-white/[0.07] bg-white/[0.025] p-4">
            <div className="flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-full border border-white/10 bg-black">
                <Sparkles className="h-4 w-4 text-cyan-400" />
              </div>

              <div>
                <div className="text-xs font-medium text-white">
                  AI Engine
                </div>

                <div className="mt-1 flex items-center gap-1.5 text-[10px] text-emerald-400">
                  <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                  Operational
                </div>
              </div>
            </div>
          </div>
        </div>
      </aside>

      {/* Main */}
      <main className="min-h-screen lg:pl-[274px]">
        {/* Topbar */}
        <header className="sticky top-0 z-30 flex h-[86px] items-center border-b border-white/[0.06] bg-[#05070a]/90 px-5 backdrop-blur-xl sm:px-8">
          <button
            onClick={() => setMobileOpen(true)}
            className="mr-4 rounded-lg border border-white/[0.08] p-2 text-gray-400 lg:hidden"
          >
            <Menu className="h-5 w-5" />
          </button>

          <div className="relative w-full max-w-[420px]">
            <Search className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-600" />
            <input
              placeholder="Search reports..."
              className="h-10 w-full rounded-lg border border-white/[0.08] bg-white/[0.025] pl-10 pr-4 text-xs text-white placeholder:text-gray-600 focus:border-cyan-400/30"
            />
          </div>

          <div className="ml-auto flex items-center gap-3">
            <button className="relative rounded-lg border border-white/[0.08] p-2.5 text-gray-500 transition hover:border-white/15 hover:text-white">
              <Bell className="h-4 w-4" />
              <span className="absolute right-2 top-2 h-1.5 w-1.5 rounded-full bg-cyan-400" />
            </button>

            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-cyan-400 text-xs font-semibold text-black">
              D
            </div>
          </div>
        </header>

        {/* Content */}
        <div className="mx-auto max-w-[1450px] px-5 py-8 sm:px-8 lg:px-10">
          {/* Heading */}
          <div className="mb-8">
            <div className="mb-3 flex items-center gap-2 text-xs text-gray-600">
              <span>Workspace</span>
              <span>/</span>
              <span className="text-gray-400">Reports</span>
            </div>

            <div className="flex flex-col justify-between gap-5 md:flex-row md:items-end">
              <div>
                <h1 className="text-3xl font-semibold tracking-tight text-white">
                  Reports
                </h1>

                <p className="mt-2 max-w-2xl text-sm text-gray-500">
                  Review security audits, engineering insights, and historical
                  analysis reports across your repositories.
                </p>
              </div>

              <button
                onClick={() => alert("Report exported successfully as PDF.")}
                className="flex w-fit items-center gap-2 rounded-lg border border-cyan-400/20 bg-cyan-400/10 px-4 py-2.5 text-xs font-medium text-cyan-300 transition hover:bg-cyan-400/15"
              >
                <Download className="h-4 w-4" />
                Export report
              </button>
            </div>
          </div>

          {/* Main report */}
          <section className="mb-6 overflow-hidden rounded-2xl border border-white/[0.08] bg-gradient-to-br from-white/[0.045] to-white/[0.015]">
            <div className="border-b border-white/[0.06] px-6 py-5">
              <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
                <div>
                  <div className="flex items-center gap-3">
                    <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-cyan-400/20 bg-cyan-400/10">
                      <Shield className="h-4 w-4 text-cyan-400" />
                    </div>

                    <div>
                      <h2 className="text-sm font-semibold text-white">
                        Security Audit
                      </h2>

                      <div className="mt-1 flex items-center gap-2 text-[11px] text-gray-500">
                        <span>{selectedReport.repository}</span>
                        <span>•</span>
                        <span>{selectedReport.branch}</span>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <span className={`flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10px] capitalize ${statusStyle}`}>
                    <CheckCircle2 className="h-3 w-3" />
                    {selectedReport.status}
                  </span>

                  <button className="rounded-lg border border-white/[0.08] p-2 text-gray-500 hover:text-white">
                    <MoreHorizontal className="h-4 w-4" />
                  </button>
                </div>
              </div>
            </div>

            <div className="grid gap-0 lg:grid-cols-[1.2fr_1fr]">
              {/* Score */}
              <div className="flex items-center gap-8 border-b border-white/[0.06] p-7 lg:border-b-0 lg:border-r">
                <ScoreRing score={selectedReport.score} />

                <div>
                  <div className="text-xs uppercase tracking-widest text-gray-600">
                    Security posture
                  </div>

                  <div className="mt-2 text-lg font-medium text-white">
                    {standing}
                  </div>

                  <div
                    className={`mt-2 flex items-center gap-1.5 text-xs ${
                      delta == null
                        ? "text-gray-500"
                        : delta >= 0
                          ? "text-emerald-400"
                          : "text-red-400"
                    }`}
                  >
                    <TrendingUp className="h-3.5 w-3.5" />
                    {delta == null
                      ? "No previous audit to compare"
                      : `${delta > 0 ? "+" : ""}${delta} points from previous audit`}
                  </div>

                  <p className="mt-4 max-w-sm text-xs leading-5 text-gray-500">
                    {selectedReport.findings === 0
                      ? "No findings were recorded for this analysis."
                      : `${selectedReport.findings} finding${selectedReport.findings === 1 ? "" : "s"} recorded for this analysis.`}
                  </p>
                </div>
              </div>

              {/* Metrics */}
              <div className="grid grid-cols-2">
                <div className="border-b border-r border-white/[0.06] p-6">
                  <div className="flex items-center gap-2 text-gray-600">
                    <ShieldAlert className="h-4 w-4" />
                    <span className="text-[10px] uppercase tracking-widest">
                      Findings
                    </span>
                  </div>

                  <div className="mt-3 text-2xl font-semibold text-white">
                    {selectedReport.findings}
                  </div>

                  <div className="mt-1 text-[11px] text-gray-600">
                    Issues detected
                  </div>
                </div>

                <div className="border-b border-white/[0.06] p-6">
                  <div className="flex items-center gap-2 text-gray-600">
                    <FileCode2 className="h-4 w-4" />
                    <span className="text-[10px] uppercase tracking-widest">
                      Status
                    </span>
                  </div>

                  <div className="mt-3 text-2xl font-semibold capitalize text-white">
                    {selectedReport.status}
                  </div>

                  <div className="mt-1 text-[11px] text-gray-600">
                    Analysis state
                  </div>
                </div>

                <div className="border-r border-white/[0.06] p-6">
                  <div className="flex items-center gap-2 text-gray-600">
                    <Clock3 className="h-4 w-4" />
                    <span className="text-[10px] uppercase tracking-widest">
                      Duration
                    </span>
                  </div>

                  <div className="mt-3 text-2xl font-semibold text-white">
                    {selectedReport.duration}
                  </div>

                  <div className="mt-1 text-[11px] text-gray-600">
                    Analysis runtime
                  </div>
                </div>

                <div className="p-6">
                  <div className="flex items-center gap-2 text-gray-600">
                    <BarChart3 className="h-4 w-4" />
                    <span className="text-[10px] uppercase tracking-widest">
                      Analysis
                    </span>
                  </div>

                  <div className="mt-3 text-2xl font-semibold text-white">
                    #{selectedReport.id}
                  </div>

                  <div className="mt-1 text-[11px] text-gray-600">
                    Report reference
                  </div>
                </div>
              </div>
            </div>
          </section>

          {/* Two-column section */}
          <div className="grid gap-6 xl:grid-cols-[1.15fr_0.85fr]">
            {/* AI Summary */}
            <section className="rounded-2xl border border-white/[0.08] bg-white/[0.02] p-6">
              <div className="mb-6 flex items-center justify-between">
                <div>
                  <div className="flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-cyan-400" />
                    <h2 className="text-sm font-semibold text-white">
                      Executive Summary
                    </h2>
                  </div>

                  <p className="mt-1 text-[11px] text-gray-600">
                    Generated from this analysis's findings
                  </p>
                </div>

                <span className="rounded-full border border-cyan-400/20 bg-cyan-400/10 px-2.5 py-1 text-[10px] text-cyan-300">
                  From findings
                </span>
              </div>

              <div className="rounded-xl border border-white/[0.06] bg-black/20 p-5">
                <p className="text-sm leading-7 text-gray-400">
                  The analysis of{" "}
                  <span className="text-white">{selectedReport.repository}</span>{" "}
                  ({selectedReport.branch}) is{" "}
                  <span className="text-white">{selectedReport.status}</span>
                  {selectedReport.status === "completed" && (
                    <>
                      {" "}and identified{" "}
                      <span className="text-orange-300">
                        {selectedReport.findings} finding
                        {selectedReport.findings === 1 ? "" : "s"}
                      </span>
                      : {selectedReport.critical} critical, {selectedReport.high} high,{" "}
                      {selectedReport.medium} medium and {selectedReport.low} low.
                    </>
                  )}
                  {selectedReport.status !== "completed" && "."}
                </p>

                {top && (
                  <p className="mt-4 text-sm leading-7 text-gray-400">
                    The most severe finding is{" "}
                    <span className="text-white">{top.message}</span> in{" "}
                    <span className="font-mono text-xs text-gray-300">
                      {top.file_path}
                      {top.line_start ? `:${top.line_start}` : ""}
                    </span>
                    .
                  </p>
                )}

                <div className="mt-5 grid gap-3 sm:grid-cols-2">
                  <div className="rounded-lg border border-red-400/10 bg-red-400/[0.04] p-4">
                    <div className="text-[10px] uppercase tracking-wider text-red-400">
                      Priority
                    </div>
                    <div className="mt-2 text-sm font-medium text-white">
                      {priority}
                    </div>
                  </div>

                  <div className="rounded-lg border border-cyan-400/10 bg-cyan-400/[0.04] p-4">
                    <div className="text-[10px] uppercase tracking-wider text-cyan-400">
                      Recommendation
                    </div>
                    <div className="mt-2 truncate text-sm font-medium text-white">
                      {top ? `Start with ${top.file_path}` : "Nothing to fix"}
                    </div>
                  </div>
                </div>
              </div>
            </section>

            {/* Severity */}
            <section className="rounded-2xl border border-white/[0.08] bg-white/[0.02] p-6">
              <div className="mb-6">
                <h2 className="text-sm font-semibold text-white">
                  Risk distribution
                </h2>

                <p className="mt-1 text-[11px] text-gray-600">
                  Findings grouped by severity
                </p>
              </div>

              <div className="space-y-5">
                {severityData.map((item) => (
                  <div key={item.label}>
                    <div className="mb-2 flex items-center justify-between text-xs">
                      <span className="text-gray-400">{item.label}</span>
                      <span className="text-gray-500">{item.value}</span>
                    </div>

                    <div className="h-2 overflow-hidden rounded-full bg-white/[0.05]">
                      <div
                        className={`h-full rounded-full ${item.color}`}
                        style={{width: `${(item.value / severityTotal)*100}%`}}
                      />
                    </div>
                  </div>
                ))}
              </div>

              <div className="mt-8 border-t border-white/[0.06] pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="text-xs text-gray-500">
                      Overall risk level
                    </div>
                    <div className={`mt-1 text-sm font-medium ${risk.text}`}>
                      {risk.label}
                    </div>
                  </div>

                  <div className={`rounded-lg border p-2.5 ${risk.box}`}>
                    <ShieldAlert className={`h-4 w-4 ${risk.text}`} />
                  </div>
                </div>
              </div>
            </section>
          </div>

          {/* Report history */}
          <section className="mt-6 overflow-hidden rounded-2xl border border-white/[0.08] bg-white/[0.02]">
            <div className="flex flex-col justify-between gap-4 border-b border-white/[0.06] px-6 py-5 sm:flex-row sm:items-center">
              <div>
                <h2 className="text-sm font-semibold text-white">
                  Report history
                </h2>
                <p className="mt-1 text-[11px] text-gray-600">
                  Previous security audits and analysis snapshots
                </p>
              </div>

              <button className="flex items-center gap-2 rounded-lg border border-white/[0.08] px-3 py-2 text-xs text-gray-400 hover:text-white">
                Filter
                <ChevronDown className="h-3.5 w-3.5" />
              </button>
            </div>

            <div className="divide-y divide-white/[0.05]">
              {reports.map((report) => (
                <Link
                  key={report.id}
                  to={`/reports/${report.id}`}                  
                  className={`group flex w-full flex-col gap-4 px-6 py-5 text-left transition hover:bg-white/[0.025] md:flex-row md:items-center ${
                    selectedReport.id === report.id
                      ? "bg-cyan-400/[0.025]"
                      : ""
                  }`}
                >
                  
                  <div className="flex min-w-0 flex-1 items-center gap-4">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-white/[0.08] bg-white/[0.025]">
                      <FileText className="h-4 w-4 text-gray-500" />
                    </div>

                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-medium text-white">
                          {report.repository}
                        </span>

                        <span className="rounded border border-white/[0.07] px-1.5 py-0.5 text-[9px] text-gray-500">
                          {report.branch}
                        </span>
                      </div>

                      <div className="mt-1 flex flex-wrap items-center gap-3 text-[10px] text-gray-600">
                        <span>{report.date}</span>
                        <span>•</span>
                        <span>{report.findings} findings</span>
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-7">
                    <div>
                      <div className="text-[9px] uppercase tracking-widest text-gray-600">
                        Score
                      </div>

                      <div
                        className={`mt-1 text-lg font-semibold ${scoreColor(report.score)}`}
                      >
                        {report.score ?? "—"}
                      </div>
                    </div>

                    <div className="hidden sm:block">
                      <div className="text-[9px] uppercase tracking-widest text-gray-600">
                        Findings
                      </div>

                      <div className="mt-1 flex items-center gap-2 text-xs">
                        <span className="text-red-400">
                          {report.critical}
                        </span>
                        <span className="text-orange-400">
                          {report.high}
                        </span>
                        <span className="text-yellow-400">
                          {report.medium}
                        </span>
                        <span className="text-blue-400">
                          {report.low}
                        </span>
                      </div>
                    </div>

                    <ArrowUpRight className="h-4 w-4 text-gray-700 transition group-hover:text-cyan-400" />
                  </div>
                </Link>
              ))}
            </div>
          </section>

          {/* Bottom info */}
          <div className="mt-6 grid gap-4 md:grid-cols-3">
            <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-5">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-cyan-400/10 p-2.5">
                  <TrendingUp className="h-4 w-4 text-cyan-400" />
                </div>

                <div>
                  <div className="text-[10px] uppercase tracking-wider text-gray-600">
                    Score trend
                  </div>
                  <div className={`mt-1 text-sm font-medium ${trend.text}`}>
                    {trend.label}
                  </div>
                </div>
              </div>
            </div>

            <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-5">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-emerald-400/10 p-2.5">
                  <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                </div>

                <div>
                  <div className="text-[10px] uppercase tracking-wider text-gray-600">
                    Last audit
                  </div>
                  <div className="mt-1 text-sm font-medium text-white">
                    {selectedReport.date}
                  </div>
                </div>
              </div>
            </div>

            <div className="rounded-xl border border-white/[0.07] bg-white/[0.02] p-5">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-purple-400/10 p-2.5">
                  <FileCode2 className="h-4 w-4 text-purple-400" />
                </div>

                <div>
                  <div className="text-[10px] uppercase tracking-wider text-gray-600">
                    Total audits
                  </div>
                  <div className="mt-1 text-sm font-medium text-white">
                    {reports.length} reports
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Footer */}
          <div className="mt-10 flex flex-col justify-between gap-3 border-t border-white/[0.06] py-6 text-[10px] text-gray-700 sm:flex-row">
            <span>CodeSentinel Security Platform</span>
            <span>AI-powered software project auditing</span>
          </div>
        </div>
      </main>
    </div>
  );
}
