import { NavLink, Outlet, Link } from "react-router-dom";
import { LayoutDashboard, FolderOpen, FilePlus2, ShieldCheck, Cpu } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "./api";

export const Logo = ({ dark = true }: { dark?: boolean }) => (
  <Link to="/" className="flex items-center gap-2 font-semibold">
    <span className="grid h-7 w-7 place-items-center rounded-md bg-navy-700"><ShieldCheck className="h-4 w-4 text-blue-300" /></span>
    <span className={dark ? "text-white" : "text-ink"}>ResolveAI</span>
  </Link>
);

export default function Layout() {
  const [h, setH] = useState<any>(null);
  useEffect(() => { api.health().then(setH).catch(() => setH({ offline: true })); }, []);
  const link = ({ isActive }: any) => `flex items-center gap-2.5 rounded-md px-3 py-2 text-sm ${isActive ? "bg-navy-700 text-white" : "text-slate-300 hover:bg-navy-800 hover:text-white"}`;
  return (
    <div className="min-h-screen md:flex">
      <aside className="flex shrink-0 flex-col bg-navy-900 p-3 md:sticky md:top-0 md:h-screen md:w-60">
        <div className="px-2 py-3"><Logo /></div>
        <nav className="mt-2 flex gap-1 md:flex-col" aria-label="Main">
          <NavLink to="/dashboard" className={link}><LayoutDashboard className="h-4 w-4" />Dashboard</NavLink>
          <NavLink to="/cases" className={link}><FolderOpen className="h-4 w-4" />Cases</NavLink>
          <NavLink to="/new" className={link}><FilePlus2 className="h-4 w-4" />New dispute</NavLink>
        </nav>
        <div className="mt-auto hidden px-2 pb-2 text-xs text-slate-400 md:block">
          <div className="flex items-center gap-1.5"><Cpu className="h-3.5 w-3.5" />
            {h?.offline ? <span className="text-amber-300">API offline</span> : h ? <span>Rule-based decisions{h.llm_enabled ? " · LLM narration on" : " · no LLM key"}</span> : "Connecting…"}</div>
          {h && !h.offline && !h.ocr_available && <div className="mt-1 text-slate-500">OCR not installed: scanned files are stored but not read.</div>}
        </div>
      </aside>
      <main className="min-w-0 flex-1 p-4 md:p-8"><div className="mx-auto max-w-6xl"><Outlet /></div></main>
    </div>
  );
}
