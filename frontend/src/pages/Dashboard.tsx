import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api";
import { Badge, Btn, Empty, ErrorBox, PageHeader, Section, Spinner, StatusBadge, inr, when, words } from "../ui";
import { FilePlus2, Play } from "lucide-react";

export default function Dashboard() {
  const [d, setD] = useState<any>(null); const [samples, setSamples] = useState<any[]>([]); const [err, setErr] = useState(""); const [busy, setBusy] = useState("");
  const nav = useNavigate();
  const load = () => { setErr(""); api.dashboard().then(setD).catch((e) => setErr(e.message)); api.samples().then(setSamples).catch(() => {}); };
  useEffect(load, []);
  const open = async (id: string) => { setBusy(id); try { const c = await api.loadSample(id, false); nav(`/cases/${c.id}`); } catch (e: any) { setErr(e.message); setBusy(""); } };
  if (err && !d) return <ErrorBox error={err} retry={load} />;
  if (!d) return <Spinner />;
  const tiles = [["Disputes investigated", d.total_investigated, `${d.total_cases} total cases`], ["Awaiting evidence", d.awaiting_evidence, "Evidence requests open"], ["Need human review", d.human_review, "Conflicts or contradictions"],
    ["Ready for reviewer", d.ready_for_review, "Evidence sufficient"], ["Amount in dispute", inr(d.amount_in_dispute), "Cases not yet reviewed"]];
  return (
    <>
      <PageHeader title="Dashboard" sub="Live view of every case stored in this workspace." actions={<Link to="/new"><Btn><FilePlus2 className="h-4 w-4" />New dispute</Btn></Link>} />
      {err && <div className="mb-4"><ErrorBox error={err} /></div>}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {tiles.map(([l, v, s]: any) => <div key={l} className="card p-4"><div className="text-xs text-slate-500">{l}</div><div className="mt-1 text-2xl font-semibold">{v}</div><div className="mt-0.5 text-xs text-slate-400">{s}</div></div>)}
      </div>
      <div className="mt-6 grid gap-6 lg:grid-cols-[2fr_1fr]">
        <Section title="Recent investigations">
          {d.recent.length === 0 ? <Empty title="No cases yet">Load a sample dispute below or create your own.</Empty> :
            <div className="-m-4 overflow-x-auto"><table className="w-full text-sm"><thead className="border-b border-line"><tr><th className="th">Case</th><th className="th">Amount</th><th className="th">Status</th><th className="th">Recommendation</th><th className="th">Updated</th></tr></thead>
              <tbody className="divide-y divide-line">{d.recent.map((c: any) => <tr key={c.id} className="hover:bg-slate-50"><td className="td"><Link to={`/cases/${c.id}`} className="font-medium text-brand hover:underline">{c.title}</Link><div className="text-xs text-slate-500">{c.order_id} · {words(c.category)}</div></td>
                <td className="td">{inr(c.amount)}</td><td className="td"><StatusBadge s={c.status} /></td><td className="td text-slate-600">{c.headline || <span className="text-slate-400">Not run</span>}</td><td className="td text-xs text-slate-500">{when(c.updated_at)}</td></tr>)}</tbody></table></div>}
        </Section>
        <Section title="Disputes by category">
          {d.categories.length === 0 ? <div className="py-8 text-center text-sm text-slate-500">No data yet.</div> :
            <div className="h-56"><ResponsiveContainer><BarChart data={d.categories} layout="vertical" margin={{ left: 10, right: 10 }}><CartesianGrid horizontal={false} stroke="#E3E8EF" /><XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} /><YAxis type="category" dataKey="label" width={110} tick={{ fontSize: 11 }} /><Tooltip /><Bar dataKey="count" fill="#2563EB" radius={[0, 3, 3, 0]} barSize={16} /></BarChart></ResponsiveContainer></div>}
        </Section>
      </div>
      <div className="mt-6"><Section title="Sample disputes" aside={<span className="text-xs text-slate-500">Synthetic data. Each opens as a new case.</span>}>
        <div className="-m-4 divide-y divide-line">{samples.map((s) => <div key={s.id} className="flex flex-wrap items-center justify-between gap-3 p-4">
          <div className="min-w-0 max-w-2xl"><div className="font-medium">{s.name} <Badge>{s.category}</Badge></div><div className="text-sm text-slate-500">{s.summary}</div></div>
          <Btn variant="secondary" disabled={!!busy} onClick={() => open(s.id)}><Play className="h-3.5 w-3.5" />{busy === s.id ? "Loading…" : "Load case"}</Btn></div>)}</div>
      </Section></div>
    </>
  );
}
