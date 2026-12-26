import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  AlertCircle,
  ArrowLeft,
  ChevronDown,
  GitBranch,
  Loader2,
  ShieldCheck,
  Zap,
} from "lucide-react";
import { api, parseGithubUrl } from "../lib/api";

const BRANCHES = ["main", "master", "develop"];

// https://github.com/owner/repo (optional .git or trailing slash)
const GITHUB_URL_REGEX =
  /^https:\/\/github\.com\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+?(\.git)?\/?$/;

export default function SubmitRepositoryPage() {
  const navigate = useNavigate();

  const [url, setUrl] = useState("");
  const [branch, setBranch] = useState("main");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();

    const cleanUrl = url.trim();

    if (!cleanUrl) {
      setError("Please enter a GitHub repository URL.");
      return;
    }

    if (!GITHUB_URL_REGEX.test(cleanUrl)) {
      setError("Enter a valid URL, e.g. https://github.com/username/repository");
      return;
    }

    setError("");
    setLoading(true);

    try{
      const {owner, name} = parseGithubUrl(cleanUrl)

      let repo;
      try{
        repo = await api.createRepository({
          github_url: cleanUrl,
          name,
          owner,
          branch,
        });
      } catch(err){
        // Backend returns 400 if this URL is already registered: reuse it
        if(err.status !== 400) throw err;
        const all = await api.listRepositories();
        repo = all.find((r)=> r.github_url === cleanUrl);
        if(!repo) throw err;
      }

      const analysis = await api.createAnalysis(repo.id);
      navigate(`/analysis/${analysis.id}`);
    } catch(err){
      setError(err.message || "Something went wrong. Please try again.");
    } finally{
      setLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen overflow-hidden bg-[#05070a] text-white">
      <div className="pointer-events-none absolute right-0 top-0 h-96 w-96 rounded-full bg-cyan-500/[0.035] blur-[100px]" />

      {/* Top bar */}
      <header className="relative flex h-20 items-center justify-between border-b border-white/[0.07] px-5 sm:px-8">
        <Link to="/" className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl border border-cyan-400/20 bg-cyan-400/10">
            <ShieldCheck className="h-5 w-5 text-cyan-400" />
          </div>
          <span className="font-semibold tracking-tight">
            Code<span className="text-cyan-400">Sentinel</span>
          </span>
        </Link>

        <Link
          to="/repositories"
          className="flex items-center gap-2 text-xs text-gray-500 transition hover:text-white"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to repositories
        </Link>
      </header>

      {/* Content */}
      <main className="relative flex items-center justify-center px-5 py-16">
        <form
          onSubmit={handleSubmit}
          noValidate
          className="cs-card w-full max-w-lg rounded-2xl border border-white/10 bg-[#0a0e13] p-6 shadow-2xl shadow-black/50 sm:p-8"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-400/10">
            <GitBranch className="h-5 w-5 text-cyan-400" />
          </div>

          <h1 className="mt-5 text-2xl font-semibold tracking-tight">
            Analyze Repository
          </h1>

          <p className="mt-2 text-sm leading-6 text-gray-500">
            Paste a public GitHub repository URL and choose a branch to start a
            security and quality audit.
          </p>

          {/* GitHub URL */}
          <div className="mt-8">
            <label
              htmlFor="repo-url"
              className="mb-2 block text-xs font-medium text-gray-400"
            >
              GitHub URL
            </label>

            <div
              className={`flex items-center rounded-xl border bg-white/2.5 px-4 transition focus-within:border-cyan-400/30 ${
                error ? "border-red-400/40" : "border-white/8"
              }`}
            >
              <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0 fill-gray-600">
                <path d="M12 .5a12 12 0 0 0-3.79 23.39c.6.11.82-.26.82-.58v-2.03c-3.34.73-4.04-1.61-4.04-1.61-.55-1.4-1.34-1.77-1.34-1.77-1.09-.75.08-.74.08-.74 1.2.08 1.84 1.23 1.84 1.23 1.07 1.83 2.81 1.3 3.49.99.11-.78.42-1.3.76-1.6-2.66-.3-5.46-1.33-5.46-5.93 0-1.31.47-2.38 1.23-3.22-.12-.3-.53-1.52.12-3.18 0 0 1-.32 3.3 1.23a11.4 11.4 0 0 1 6 0c2.29-1.55 3.29-1.23 3.29-1.23.65 1.66.24 2.88.12 3.18.77.84 1.23 1.91 1.23 3.22 0 4.61-2.8 5.62-5.47 5.92.43.37.81 1.1.81 2.22v3.29c0 .32.22.69.83.57A12 12 0 0 0 12 .5Z" />
              </svg>

              <input
                id="repo-url"
                type="url"
                value={url}
                onChange={(e) => {
                  setUrl(e.target.value);
                  if (error) setError("");
                }}
                disabled={loading}
                placeholder="https://github.com/username/repository"
                autoFocus
                className="h-11 w-full bg-transparent px-3 text-sm text-white outline-none placeholder:text-gray-700 disabled:opacity-60"
              />
            </div>

            {error && (
              <p className="mt-2 flex items-center gap-1.5 text-xs text-red-400">
                <AlertCircle className="h-3.5 w-3.5" />
                {error}
              </p>
            )}
          </div>

          {/* Branch */}
          <div className="mt-5">
            <label
              htmlFor="repo-branch"
              className="mb-2 block text-xs font-medium text-gray-400"
            >
              Branch
            </label>

            <div className="relative">
              <GitBranch className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-600" />

              <select
                id="repo-branch"
                value={branch}
                onChange={(e) => setBranch(e.target.value)}
                disabled={loading}
                className="h-11 w-full appearance-none rounded-xl border border-white/8 bg-white/2.5 pl-11 pr-10 text-sm text-white outline-none transition focus:border-cyan-400/30 disabled:opacity-60"
              >
                {BRANCHES.map((b) => (
                  <option key={b} value={b} className="bg-[#0a0e13]">
                    {b}
                  </option>
                ))}
              </select>

              <ChevronDown className="pointer-events-none absolute right-4 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-600" />
            </div>
          </div>

          {/* Submit */}
          <button
            type="submit"
            disabled={loading}
            className="mt-8 flex h-11 w-full items-center justify-center gap-2 rounded-xl bg-cyan-400 text-sm font-semibold text-black transition hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Starting audit...
              </>
            ) : (
              <>
                <Zap className="h-4 w-4" />
                Start Audit
              </>
            )}
          </button>
        </form>
      </main>
    </div>
  );
}