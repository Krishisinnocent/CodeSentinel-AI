import {
  Activity,
  ArrowUpRight,
  Bell,
  Bug,
  ChevronDown,
  Clock3,
  FileCode2,
  FolderGit2,
  LayoutDashboard,
  LogOut,
  Menu,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  TriangleAlert,
  X,
  Zap,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, buildReports, countBySeverity, severityRank, timeAgo, toFinding } from "../lib/api";

const severityStyle = {
  Critical: { icon: ShieldCheck, color: "text-red-400", bg: "bg-red-400/10", border: "border-red-400/20" },
  High: { icon: Bug, color: "text-orange-400", bg: "bg-orange-400/10", border: "border-orange-400/20" },
  Medium: { icon: TriangleAlert, color: "text-yellow-400", bg: "bg-yellow-400/10", border: "border-yellow-400/20" },
  Low: { icon: Bug, color: "text-blue-400", bg: "bg-blue-400/10", border: "border-blue-400/20" },
  Info: { icon: Bug, color: "text-gray-400", bg: "bg-gray-400/10", border: "border-gray-400/20" },
};

// Smooth-ish line + area path for scores (0-100) inside a 900x220 viewBox
function buildChart(scores) {
  const W = 900, H = 220, PAD = 20;
  const pts = scores.map((v, i) => [
    scores.length === 1 ? W / 2 : (i / (scores.length - 1)) * W,
    PAD + (1 - v / 100) * (H - PAD * 2),
  ]);
  const line = pts.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(" ");
  const area = `${line} L${pts[pts.length - 1][0]} ${H} L${pts[0][0]} ${H} Z`;
  return { line, area, last: pts[pts.length - 1] };
}

export default function Dashboard() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const navigate = useNavigate();

  const [reports, setReports] = useState([]);
  const [findings, setFindings] = useState([]);
  const [repoCount, setRepoCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    Promise.all([api.listAnalyses(), api.listRepositories(), api.listFindings()])
      .then(([analyses, repos, allFindings]) => {
        if (cancelled) return;
        setReports(buildReports(analyses, repos, allFindings));
        setFindings(allFindings);
        setRepoCount(repos.length);
      })
      .catch((e) => !cancelled && setError(e.message))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, []);

  // reports are newest-first; "latest" is the newest finished analysis
  const latest = reports.find((r) => r.status === "completed") || reports[0] || null;
  const scored = reports.filter((r) => r.score != null);
  const score = scored.length ? scored[0].score : null;
  const scoreDelta = scored.length > 1 ? scored[0].score - scored[1].score : null;

  const latestFindings = latest
    ? findings.filter((f) => f.analysis_id === latest.id).map(toFinding)
    : [];
  const recentFindings = [...latestFindings]
    .sort((a, b) => severityRank(a.severity) - severityRank(b.severity))
    .slice(0, 3);
  const counts = countBySeverity(latestFindings);
  const countTotal = latestFindings.length || 1;

  const history = scored.slice(0, 10).reverse(); // oldest -> newest
  const chart = history.length ? buildChart(history.map((r) => r.score)) : null;
  const dateIdx = [
    ...new Set(
      history.length > 1
        ? [0, 0.25, 0.5, 0.75, 1].map((f) => Math.round(f * (history.length - 1)))
        : history.map((_, i) => i)
    ),
  ];
  const dates = dateIdx.map((i) => history[i].date);

  return (
    <div className="min-h-screen bg-[#05070a] text-white">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <button
          aria-label="Close sidebar"
          onClick={() => setSidebarOpen(false)}
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden"
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-white/[0.07] bg-[#070a0e] transition-transform duration-300 lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Logo */}
        <div className="flex h-20 items-center justify-between border-b border-white/[0.07] px-6">
          <Link to="/" className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-cyan-400/20 bg-cyan-400/10">
              <ShieldCheck className="h-5 w-5 text-cyan-400" />
            </div>

            <span className="font-semibold tracking-tight">
              Code<span className="text-cyan-400">Sentinel</span>
            </span>
          </Link>

          <button
            onClick={() => setSidebarOpen(false)}
            className="rounded-lg p-2 text-gray-500 hover:bg-white/5 hover:text-white lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Navigation */}
        <div className="flex-1 px-4 py-6">
          <NavSection title="Overview">
            <SidebarItem
              icon={<LayoutDashboard />}
              label="Dashboard"
              active
            />
          </NavSection>

          <NavSection title="Workspace">
            <SidebarItem icon={<FolderGit2 />} label="Repositories" />
            <SidebarItem icon={<Activity />} label="Analyses" />
            <SidebarItem icon={<Bug />} label="Findings" />
            <SidebarItem icon={<FileCode2 />} label="Reports" />
          </NavSection>

          <NavSection title="System">
            <SidebarItem icon={<Settings />} label="Settings" />
          </NavSection>
        </div>

        {/* Bottom project card */}
        <div className="border-t border-white/[0.07] p-4">
          <div className="rounded-xl border border-white/[0.07] bg-white/2.5 p-4">
            <div className="flex items-center gap-2">
              <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-cyan-400/10">
                <Sparkles className="h-3.5 w-3.5 text-cyan-400" />
              </div>

              <div>
                <p className="text-xs font-medium">AI Engine</p>
                <p className="text-[10px] text-emerald-400">
                  ● Operational
                </p>
              </div>
            </div>
          </div>

          <Link
            to="/login"
            className="mt-3 flex w-full items-center gap-3 rounded-lg px-2 py-2 text-xs text-gray-500 transition hover:bg-white/5 hover:text-white"
          >
            <LogOut className="h-4 w-4" />
            Sign out
          </Link>
        </div>
      </aside>

      {/* Main */}
      <div className="lg:pl-64">
        {/* Topbar */}
        <header className="sticky top-0 z-30 flex h-20 items-center justify-between border-b border-white/[0.07] bg-[#05070a]/80 px-5 backdrop-blur-xl sm:px-8">
          <div className="flex items-center gap-4">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-white/[0.07] p-2 text-gray-400 hover:text-white lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>

            <div className="hidden items-center gap-2 rounded-lg border border-white/[0.07] bg-white/2 px-3 py-2 md:flex">
              <Search className="h-4 w-4 text-gray-600" />

              <span className="text-xs text-gray-600">
                Search projects...
              </span>

              <kbd className="ml-8 rounded border border-white/10 px-1.5 py-0.5 text-[9px] text-gray-600">
                ⌘ K
              </kbd>
            </div>

            <span className="text-sm font-medium md:hidden">Dashboard</span>
          </div>

          <div className="flex items-center gap-3">
            <button className="relative rounded-lg border border-white/[0.07] p-2.5 text-gray-400 transition hover:bg-white/5 hover:text-white">
              <Bell className="h-4 w-4" />

              <span className="absolute right-2 top-2 h-1.5 w-1.5 rounded-full bg-cyan-400" />
            </button>

            <div className="hidden h-6 w-px bg-white/8 sm:block" />

            <button className="flex items-center gap-3 rounded-lg px-2 py-1.5 hover:bg-white/4">
              <div className="flex h-8 w-8 items-center justify-center rounded-full bg-linear-to-br from-cyan-400 to-blue-500 text-xs font-bold text-black">
                D
              </div>

              <div className="hidden text-left sm:block">
                <p className="text-xs font-medium">Dhyey</p>
                <p className="text-[10px] text-gray-600">Developer</p>
              </div>

              <ChevronDown className="hidden h-3.5 w-3.5 text-gray-600 sm:block" />
            </button>
          </div>
        </header>

        {/* Dashboard content */}
        <main className="relative overflow-hidden px-5 py-8 sm:px-8 lg:px-10">
          {/* Background glow */}
          <div className="pointer-events-none absolute right-0 top-0 h-96 w-96 rounded-full bg-cyan-500/[0.035] blur-[100px]" />

          <div className="relative mx-auto max-w-375">
            {/* Header */}
            <div className="flex flex-col justify-between gap-5 md:flex-row md:items-end">
              <div>
                <div className="mb-3 flex items-center gap-2 text-xs text-gray-600">
                  <span>Workspace</span>
                  <span>/</span>
                  <span className="text-gray-400">Overview</span>
                </div>

                <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
                  Good afternoon, Dhyey.
                </h1>

                <p className="mt-2 text-sm text-gray-500">
                  Here's the latest security and code-quality overview.
                </p>
              </div>

              <button
                onClick={() => navigate(`/repositories`)}
                className="flex w-fit items-center gap-2 rounded-xl bg-cyan-400 px-4 py-2.5 text-sm font-semibold text-black transition hover:bg-cyan-300"
              >
                <Zap className="h-4 w-4" />
                New analysis
              </button>
            </div>

            {error && (
              <p className="mt-6 rounded-xl border border-red-400/20 bg-red-400/5 px-4 py-3 text-sm text-red-400">
                {error}
              </p>
            )}

            {/* Stats */}
            <div className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard
                label="Security score"
                value={score ?? "—"}
                suffix={score != null ? "/100" : undefined}
                trend={scoreDelta != null ? `${scoreDelta > 0 ? "+" : ""}${scoreDelta}` : undefined}
                trendPositive={scoreDelta >= 0}
                icon={<ShieldCheck />}
              />

              <StatCard
                label="Open findings"
                value={latest ? latest.findings : "—"}
                icon={<Bug />}
              />

              <StatCard
                label="Repositories"
                value={repoCount}
                icon={<FileCode2 />}
              />

              <StatCard
                label="Analyses"
                value={reports.length}
                icon={<Activity />}
              />
            </div>

            {/* Main grid */}
            <div className="mt-4 grid gap-4 xl:grid-cols-3">
              {/* Chart */}
              <div className="cs-card rounded-2xl p-6 xl:col-span-2">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-xs text-gray-600">Security health</p>

                    <h2 className="mt-1 text-lg font-semibold">
                      Project score
                    </h2>
                  </div>

                  <button className="rounded-lg border border-white/[0.07] px-3 py-2 text-[10px] text-gray-500 hover:bg-white/5">
                    Last 10 analyses
                    <ChevronDown className="ml-2 inline h-3 w-3" />
                  </button>
                </div>

                <div className="mt-8 flex items-end gap-3">
                  <span className="text-4xl font-semibold">{score ?? "—"}</span>
                  {scoreDelta != null && (
                    <span className={`mb-1 text-xs ${scoreDelta >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                      {scoreDelta > 0 ? "+" : ""}{scoreDelta} since previous analysis
                    </span>
                  )}
                </div>

                {/* Chart */}
                <div className="mt-6 h-56">
                  <svg
                    viewBox="0 0 900 220"
                    preserveAspectRatio="none"
                    className="h-full w-full"
                  >
                    <defs>
                      <linearGradient
                        id="dashboardGradient"
                        x1="0"
                        x2="0"
                        y1="0"
                        y2="1"
                      >
                        <stop
                          offset="0%"
                          stopColor="#22d3ee"
                          stopOpacity="0.18"
                        />

                        <stop
                          offset="100%"
                          stopColor="#22d3ee"
                          stopOpacity="0"
                        />
                      </linearGradient>
                    </defs>

                    <g opacity="0.35">
                      <line
                        x1="0"
                        y1="20"
                        x2="900"
                        y2="20"
                        stroke="white"
                        strokeOpacity="0.08"
                      />
                      <line
                        x1="0"
                        y1="75"
                        x2="900"
                        y2="75"
                        stroke="white"
                        strokeOpacity="0.08"
                      />
                      <line
                        x1="0"
                        y1="130"
                        x2="900"
                        y2="130"
                        stroke="white"
                        strokeOpacity="0.08"
                      />
                      <line
                        x1="0"
                        y1="185"
                        x2="900"
                        y2="185"
                        stroke="white"
                        strokeOpacity="0.08"
                      />
                    </g>

                    {chart && (
                      <>
                        <path d={chart.area} fill="url(#dashboardGradient)" />

                        <path
                          d={chart.line}
                          fill="none"
                          stroke="#22d3ee"
                          strokeWidth="3"
                          vectorEffect="non-scaling-stroke"
                        />

                        <circle cx={chart.last[0]} cy={chart.last[1]} r="5" fill="#22d3ee" />
                      </>
                    )}
                  </svg>
                </div>

                {!chart && (
                  <p className="mt-2 text-center text-xs text-gray-600">
                    {loading ? "Loading..." : "Scores will chart here once analyses report a score."}
                  </p>
                )}

                <div className="mt-2 flex justify-between text-[10px] text-gray-700">
                  {dates.map((d, i) => (
                    <span key={i}>{d}</span>
                  ))}
                </div>
              </div>

              {/* Score */}
              <div className="cs-card rounded-2xl p-6">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-xs text-gray-600">Current status</p>
                    <h2 className="mt-1 text-lg font-semibold">
                      Security posture
                    </h2>
                  </div>

                  <ShieldCheck className="h-5 w-5 text-cyan-400" />
                </div>

                <div className="mt-8 flex justify-center">
                  <div className="relative flex h-44 w-44 items-center justify-center">
                    <svg viewBox="0 0 120 120" className="absolute inset-0 h-full w-full -rotate-90">
                      <circle cx="60" cy="60" r="52" fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="9" />
                      <circle
                        cx="60"
                        cy="60"
                        r="52"
                        fill="none"
                        stroke="#22d3ee"
                        strokeWidth="9"
                        strokeLinecap="round"
                        strokeDasharray={2 * Math.PI * 52}
                        strokeDashoffset={2 * Math.PI * 52 * (1 - (score ?? 0) / 100)}
                      />
                    </svg>

                    <div className="text-center">
                      <p className="text-4xl font-semibold">{score ?? "—"}</p>
                      <p className="mt-1 text-xs text-gray-600">out of 100</p>
                    </div>
                  </div>
                </div>

                <div className="mt-7 space-y-3">
                  {["critical", "high", "medium", "low"].map((k) => (
                    <ScoreRow
                      key={k}
                      label={k.charAt(0).toUpperCase() + k.slice(1) + " findings"}
                      value={counts[k]}
                      width={`${(counts[k] / countTotal) * 100}%`}
                    />
                  ))}
                </div>
              </div>
            </div>

            {/* Bottom grid */}
            <div className="mt-4 grid gap-4 xl:grid-cols-3">
              {/* Findings */}
              <div className="cs-card rounded-2xl p-6 xl:col-span-2">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-xs text-gray-600">Attention required</p>

                    <h2 className="mt-1 text-lg font-semibold">
                      Recent findings
                    </h2>
                  </div>

                  <Link
                    to={latest ? `/findings?analysis=${latest.id}` : "/findings"}
                    className="flex items-center gap-1 text-xs text-cyan-400 hover:text-cyan-300"
                  >
                    View all
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </Link>
                </div>

                <div className="mt-5 divide-y divide-white/6">
                  {recentFindings.map((finding) => {
                    const st = severityStyle[finding.severity] || severityStyle.Low;
                    const Icon = st.icon;

                    return (
                      <Link
                        to={`/findings?analysis=${finding.analysisId}`}
                        key={finding.id}
                        className="flex items-center gap-4 py-4 transition hover:opacity-80"
                      >
                        <div
                          className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${st.bg} ${st.color}`}
                        >
                          <Icon className="h-4 w-4" />
                        </div>

                        <div className="min-w-0 flex-1">
                          <p className="truncate text-sm font-medium">
                            {finding.title}
                          </p>

                          <p className="mt-1 truncate text-xs text-gray-600">
                            {finding.file}
                            {finding.line ? ` • Line ${finding.line}` : ""}
                          </p>
                        </div>

                        <span
                          className={`hidden rounded-md border px-2 py-1 text-[9px] font-medium sm:block ${st.bg} ${st.border} ${st.color}`}
                        >
                          {finding.severity}
                        </span>

                        <ArrowUpRight className="h-4 w-4 text-gray-700" />
                      </Link>
                    );
                  })}

                  {recentFindings.length === 0 && (
                    <p className="py-8 text-center text-xs text-gray-600">
                      {loading ? "Loading..." : "No findings yet."}
                    </p>
                  )}
                </div>
              </div>

              {/* Recent analysis */}
              <div className="cs-card rounded-2xl p-6">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-xs text-gray-600">Activity</p>

                    <h2 className="mt-1 text-lg font-semibold">
                      Recent analyses
                    </h2>
                  </div>

                  <Clock3 className="h-4 w-4 text-gray-600" />
                </div>

                <div className="mt-6 space-y-5">
                  {reports.slice(0, 3).map((r) => (
                    <AnalysisItem
                      key={r.id}
                      id={r.id}
                      project={r.repository}
                      branch={r.branch}
                      score={r.score ?? "—"}
                      time={r.at ? timeAgo(r.at) : r.status}
                    />
                  ))}

                  {reports.length === 0 && (
                    <p className="py-4 text-center text-xs text-gray-600">
                      {loading ? "Loading..." : "No analyses yet."}
                    </p>
                  )}
                </div>

                <Link
                  to="/reports"
                  className="mt-6 block w-full text-center rounded-lg border border-white/[0.07] py-2.5 text-xs text-gray-400 transition hover:bg-white/5 hover:text-white"
                >
                  View analysis history
                </Link>
              </div>
            </div>

            {/* Footer status */}
            <div className="mt-5 flex flex-col gap-3 border-t border-white/6 pt-5 text-[10px] text-gray-600 sm:flex-row sm:items-center sm:justify-between">
              <div className="flex items-center gap-2">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                All systems operational
              </div>

              <span>Last updated just now</span>
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}

/* ================= COMPONENTS ================= */

function NavSection({ title, children }) {
  return (
    <div className="mb-7">
      <p className="mb-2 px-3 text-[9px] font-semibold uppercase tracking-[0.18em] text-gray-700">
        {title}
      </p>

      <div className="space-y-1">{children}</div>
    </div>
  );
}

function SidebarItem({ icon, label, active = false }) {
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
          : "text-gray-500 hover:bg-white/4 hover:text-gray-200"
      }`}
    >
      <span className="[&_svg]:h-4 [&_svg]:w-4">{icon}</span>
      {label}
    </Link>
  );
}

function StatCard({
  label,
  value,
  suffix,
  trend,
  trendPositive,
  icon,
}) {
  return (
    <div className="cs-card group rounded-2xl p-5 transition hover:border-cyan-400/20">
      <div className="flex items-center justify-between">
        <span className="text-xs text-gray-600">{label}</span>

        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-cyan-400/10 text-cyan-400 [&_svg]:h-4 [&_svg]:w-4">
          {icon}
        </div>
      </div>

      <div className="mt-5 flex items-end justify-between">
        <div className="text-3xl font-semibold tracking-tight">
          {value}

          {suffix && (
            <span className="ml-1 text-xs font-normal text-gray-600">
              {suffix}
            </span>
          )}
        </div>

        {trend && (
          <span
            className={`text-[10px] ${
              trendPositive ? "text-emerald-400" : "text-red-400"
            }`}
          >
            {trend}
          </span>
        )}
      </div>
    </div>
  );
}

function ScoreRow({ label, value, width }) {
  return (
    <div>
      <div className="mb-1.5 flex justify-between text-[10px]">
        <span className="text-gray-500">{label}</span>
        <span className="text-gray-400">{value}</span>
      </div>

      <div className="h-1.5 overflow-hidden rounded-full bg-white/5">
        <div
          className="h-full rounded-full bg-cyan-400"
          style={{ width }}
        />
      </div>
    </div>
  );
}

function AnalysisItem({ id, project, branch, score, time }) {
  return (
    <Link to={`/analysis/${id}`} className="flex items-center gap-3 transition hover:opacity-80">
      <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-white/4">
        <FolderGit2 className="h-3.5 w-3.5 text-gray-500" />
      </div>

      <div className="min-w-0 flex-1">
        <p className="truncate text-xs font-medium">{project}</p>

        <p className="mt-1 text-[9px] text-gray-600">
          {branch} • {time}
        </p>
      </div>

      <span className="text-xs font-semibold text-emerald-400">
        {score}
      </span>
    </Link>
  );
}
