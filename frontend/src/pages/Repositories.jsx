import {
  Activity,
  ArrowUpRight,
  Bell,
  CheckCircle2,
  ChevronDown,
  Clock3,
  Code2,
  FileCode2,
  FolderGit2,
  GitBranch,
  LayoutDashboard,
  LogOut,
  Menu,
  Plus,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  X,
  Zap,
} from "lucide-react";

import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, timeAgo } from "../lib/api";

export default function RepositoriesPage() {

  const navigate = useNavigate();

  const [sidebarOpen, setSidebarOpen] = useState(false);  
  const [search, setSearch] = useState("");
  const [repositories, setRepositories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    Promise.all([api.listRepositories(), api.listAnalyses()])
      .then(([repos, analyses]) => {
        if (cancelled) return;
        // latest analysis per repository (highest id)
        const latest = {};
        analyses.forEach((a) => {
          if (!latest[a.repository_id] || a.id > latest[a.repository_id].id) {
            latest[a.repository_id] = a;
          }
        });
        setRepositories(
          repos.map((r) => {
            const a = latest[r.id];
            return {
              id: r.id,
              name: r.name,
              owner: r.owner,
              description: r.github_url,
              branch: r.branch,
              language: r.language || "Unknown language",
              initials: r.name.slice(0, 2).toUpperCase(),
              status: a ? a.status : "not analyzed",
              lastAnalyzed: a ? timeAgo(a.completed_at || a.started_at) : "never",
              analysisId: a ? a.id : null,
            };
          })
        );
      })
      .catch((e) => !cancelled && setError(e.message))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, []);

  const filteredRepositories = repositories.filter((repo) =>
    `${repo.name} ${repo.owner} ${repo.description}`
      .toLowerCase()
      .includes(search.toLowerCase())
  );

  const completedCount = repositories.filter((r) => r.status === "completed").length;
  const activeCount = repositories.filter((r) =>
    ["pending", "running"].includes(r.status)
  ).length;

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

        <div className="flex-1 px-4 py-6">
          <NavSection title="Overview">
            <SidebarItem
              icon={<LayoutDashboard />}
              label="Dashboard"
              href="/dashboard"
            />
          </NavSection>

          <NavSection title="Workspace">
            <SidebarItem
              icon={<FolderGit2 />}
              label="Repositories"
              active
              href="/repositories"
            />

            <SidebarItem
              icon={<Activity />}
              label="Analyses"
              href="/analysis"
            />

            <SidebarItem
              icon={<Code2 />}
              label="Findings"
              href="/findings"
            />

            <SidebarItem
              icon={<FileCode2 />}
              label="Reports"
              href="/reports"
            />
          </NavSection>

          <NavSection title="System">
            <SidebarItem
              icon={<Settings />}
              label="Settings"
              href="/settings"
            />
          </NavSection>
        </div>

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
            className="mt-3 flex w-full items-center gap-3 rounded-lg px-2 py-2 text-xs text-gray-500 hover:bg-white/5 hover:text-white"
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

            <span className="text-sm font-medium md:hidden">
              Repositories
            </span>
          </div>

          <div className="flex items-center gap-3">
            <button className="relative rounded-lg border border-white/[0.07] p-2.5 text-gray-400 hover:bg-white/5 hover:text-white">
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

        {/* Content */}
        <main className="relative overflow-hidden px-5 py-8 sm:px-8 lg:px-10">
          <div className="pointer-events-none absolute right-0 top-0 h-96 w-96 rounded-full bg-cyan-500/[0.035] blur-[100px]" />

          <div className="relative mx-auto max-w-375">
            {/* Header */}
            <div className="flex flex-col justify-between gap-5 md:flex-row md:items-end">
              <div>
                <div className="mb-3 flex items-center gap-2 text-xs text-gray-600">
                  <span>Workspace</span>
                  <span>/</span>
                  <span className="text-gray-400">Repositories</span>
                </div>

                <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">
                  Repositories
                </h1>

                <p className="mt-2 text-sm text-gray-500">
                  Manage and audit the projects connected to CodeSentinel.
                </p>
              </div>

              <button
                onClick={()=> navigate('/repositories/new')}
                className="flex w-fit items-center gap-2 rounded-xl bg-cyan-400 px-4 py-2.5 text-sm font-semibold text-black transition hover:bg-cyan-300"
              >
                <Plus className="h-4 w-4" />
                Add repository
              </button>
            </div>

            {/* Search + filters */}
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <div className="relative flex-1">
                <Search className="absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-600" />

                <input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search repositories..."
                  className="h-11 w-full rounded-xl border border-white/8 bg-white/2.5 pl-11 pr-4 text-sm text-white placeholder:text-gray-600 outline-none transition focus:border-cyan-400/30"
                />
              </div>

              <button className="flex h-11 items-center justify-between gap-8 rounded-xl border border-white/8 bg-white/2.5 px-4 text-xs text-gray-400">
                All repositories
                <ChevronDown className="h-3.5 w-3.5" />
              </button>

              <button className="flex h-11 items-center gap-2 rounded-xl border border-white/8 bg-white/2.5 px-4 text-xs text-gray-400 hover:text-white">
                <GitBranch className="h-3.5 w-3.5" />
                All branches
              </button>
            </div>

            {/* Summary */}
            <div className="mt-6 grid gap-3 sm:grid-cols-3">
              <MiniStat
                label="Connected repositories"
                value={repositories.length}
                icon={<FolderGit2 />}
              />

              <MiniStat
                label="Analyzed"
                value={completedCount}
                icon={<CheckCircle2 />}
              />

              <MiniStat
                label="In progress"
                value={activeCount}
                icon={<Clock3 />}
              />
            </div>

            {/* Repository list */}
            <div className="mt-8 space-y-4">
              {loading && (
                <p className="py-10 text-center text-sm text-gray-500">
                  Loading repositories...
                </p>
              )}

              {error && (
                <p className="rounded-xl border border-red-400/20 bg-red-400/5 px-4 py-3 text-sm text-red-400">
                  {error}
                </p>
              )}

              {filteredRepositories.map((repo) => (
                <RepositoryCard key={repo.id} repo={repo} />
              ))}

              {!loading && !error && filteredRepositories.length === 0 && (
                <div className="cs-card rounded-2xl py-16 text-center">
                  <FolderGit2 className="mx-auto h-8 w-8 text-gray-700" />

                  <p className="mt-4 text-sm font-medium">
                    No repositories found
                  </p>

                  <p className="mt-1 text-xs text-gray-600">
                    {repositories.length === 0
                      ? "Add your first repository to get started."
                      : "Try a different search term."}
                  </p>
                </div>
              )}
            </div>

            {/* Bottom */}
            <div className="mt-8 flex items-center justify-between border-t border-white/6 pt-5 text-[10px] text-gray-600">
              <div className="flex items-center gap-2">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                GitHub integration connected
              </div>

              <span>{filteredRepositories.length} repositories</span>
            </div>
          </div>
        </main>
      </div>

      
    </div>
  );
}

/* ================= SIDEBAR ================= */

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

function SidebarItem({
  icon,
  label,
  active = false,
  href,
}) {
  return (
    <Link
      to={href}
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

/* ================= STATS ================= */

function MiniStat({ label, value, icon }) {
  return (
    <div className="cs-card flex items-center gap-4 rounded-xl p-4">
      <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-cyan-400/10 text-cyan-400 [&_svg]:h-4 [&_svg]:w-4">
        {icon}
      </div>

      <div>
        <p className="text-lg font-semibold">{value}</p>
        <p className="text-[10px] text-gray-600">{label}</p>
      </div>
    </div>
  );
}

/* ================= REPOSITORY CARD ================= */

function RepositoryCard({ repo }) {
  const navigate = useNavigate();
  const [starting, setStarting] = useState(false);
  const healthy = repo.status === "completed";
  const failed = repo.status === "failed";

  const analyze = async () => {
    setStarting(true);
    try {
      const a = await api.createAnalysis(repo.id);
      navigate(`/analysis/${a.id}`);
    } catch {
      setStarting(false);
    }
  };

  return (
    <div className="cs-card group rounded-2xl p-5 transition duration-300 hover:border-cyan-400/20 sm:p-6">
      <div className="flex flex-col gap-6 lg:flex-row lg:items-center">
        {/* Repo identity */}
        <div className="flex min-w-0 flex-1 items-start gap-4">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-white/[0.07] bg-white/[0.035] text-sm font-semibold text-cyan-300">
            {repo.initials}
          </div>

          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-3">
              <h2 className="truncate text-base font-semibold">
                {repo.name}
              </h2>

              <span
                className={`rounded-md border px-2 py-1 text-[9px] ${
                  healthy
                    ? "border-emerald-400/20 bg-emerald-400/5 text-emerald-400"
                    : failed
                    ? "border-red-400/20 bg-red-400/5 text-red-400"
                    : "border-yellow-400/20 bg-yellow-400/5 text-yellow-400"
                }`}
              >
                ● {repo.status.charAt(0).toUpperCase() + repo.status.slice(1)}
              </span>
            </div>

            <p className="mt-1 truncate text-xs text-gray-500">
              {repo.description}
            </p>

            <div className="mt-3 flex flex-wrap items-center gap-3 text-[10px] text-gray-600">
              <span className="flex items-center gap-1.5">
                <GitBranch className="h-3 w-3" />
                {repo.branch}
              </span>

              <span>•</span>

              <span>{repo.language}</span>

              <span>•</span>

              <span>Analyzed {repo.lastAnalyzed}</span>
            </div>
          </div>
        </div>

        {/* Score */}
        <div className="flex items-center gap-7 border-t border-white/6 pt-5 lg:border-l lg:border-t-0 lg:pl-7 lg:pt-0">
          <div>
            <p className="text-[9px] uppercase tracking-widest text-gray-700">
              Security
            </p>

            <p className="mt-1 text-lg font-semibold text-emerald-400">
              —
            </p>
          </div>

          <div>
            <p className="text-[9px] uppercase tracking-widest text-gray-700">
              Quality
            </p>

            <p className="mt-1 text-lg font-semibold">
              —
            </p>
          </div>

          <div className="hidden sm:block">
            <p className="text-[9px] uppercase tracking-widest text-gray-700">
              Overall
            </p>

            <p className="mt-1 text-lg font-semibold text-cyan-400">
              —
            </p>
          </div>
        </div>

        {/* Action */}
        <div className="flex items-center gap-2 lg:ml-2">
          <button
            disabled={!repo.analysisId}
            onClick={() => navigate(`/analysis/${repo.analysisId}`)}
            className="flex flex-1 items-center justify-center gap-2 rounded-lg border disabled:cursor-not-allowed disabled:opacity-40 border-white/8 bg-white/2.5 px-4 py-2.5 text-xs font-medium text-gray-300 transition hover:bg-white/6 hover:text-white sm:flex-none"
          >
            View
            <ArrowUpRight className="h-3.5 w-3.5" />
          </button>

          <button
            disabled={starting}
            onClick={analyze}
            className="flex flex-1 items-center justify-center gap-2 rounded-lg bg-cyan-400 disabled:opacity-60 px-4 py-2.5 text-xs font-semibold text-black transition hover:bg-cyan-300 sm:flex-none"
          >
            <Zap className="h-3.5 w-3.5" />
            Analyze
          </button>
        </div>
      </div>
    </div>
  );
}

