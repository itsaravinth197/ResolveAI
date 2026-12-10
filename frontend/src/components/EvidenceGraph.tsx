import { useMemo } from "react";
import ReactFlow, { Background, Controls, Handle, MarkerType, Position } from "reactflow";

const KIND: Record<string, { bar: string; label: string }> = {
  claim_customer: { bar: "#2563EB", label: "Customer claim" }, claim_seller: { bar: "#B45309", label: "Seller claim" }, payment: { bar: "#0F766E", label: "Payment" },
  delivery: { bar: "#0F766E", label: "Delivery" }, evidence: { bar: "#475569", label: "Evidence" }, policy: { bar: "#6D28D9", label: "Policy" },
  contradiction: { bar: "#B42318", label: "Contradiction" }, missing: { bar: "#D97706", label: "Missing evidence" }, recommendation: { bar: "#0B1B33", label: "Recommendation" },
};
const REL: Record<string, { color: string; dash?: string; label?: string }> = {
  supports: { color: "#2563EB", label: "supports" }, contradicts: { color: "#B42318", label: "contradicts" }, unverified: { color: "#D97706", dash: "5 4", label: "unverified" },
  involved: { color: "#94A3B8" }, drives: { color: "#B42318" }, blocks: { color: "#D97706", dash: "5 4", label: "blocks" }, governs: { color: "#6D28D9" },
};

function Card({ data }: any) {
  const k = KIND[data.kind] || KIND.evidence;
  return (
    <div className={`w-[250px] rounded-md border bg-white shadow-sm ${data.simulated ? "border-dashed border-violet-400" : "border-line"}`} style={{ borderLeft: `4px solid ${k.bar}` }}>
      <Handle type="target" position={Position.Left} style={{ background: k.bar }} /><Handle type="source" position={Position.Right} style={{ background: k.bar }} />
      <div className="px-3 py-2"><div className="text-[11px] text-slate-500">{k.label}{data.simulated && <span className="ml-1 font-medium text-violet-700">· simulated</span>}</div>
        <div className="text-[13px] font-medium leading-snug">{data.label}</div>{data.sub && <div className="mt-0.5 line-clamp-3 text-[11px] text-slate-500">{data.sub}</div>}</div>
    </div>
  );
}
const nodeTypes = { card: Card };

export default function EvidenceGraph({ graph, height = 560 }: { graph: any; height?: number }) {
  const { nodes, edges } = useMemo(() => ({
    nodes: graph.nodes.map((n: any) => ({ id: n.id, type: "card", position: n.position, data: n })),
    edges: graph.edges.map((e: any) => { const r = REL[e.relation] || REL.involved; return { id: e.id, source: e.source, target: e.target, label: r.label, animated: false, style: { stroke: r.color, strokeDasharray: r.dash, strokeWidth: 1.6 },
      markerEnd: { type: MarkerType.ArrowClosed, color: r.color }, labelStyle: { fontSize: 10, fill: r.color }, labelBgStyle: { fill: "#fff" }, data: e }; }),
  }), [graph]);
  return (
    <div>
      <div className="mb-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-600">
        {Object.values(KIND).map((k) => <span key={k.label} className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-sm" style={{ background: k.bar }} />{k.label}</span>)}
        <span className="inline-flex items-center gap-1.5"><span className="h-0 w-5 border-t-2 border-dashed border-violet-400" />Simulated item</span>
      </div>
      <div className="overflow-hidden rounded-lg border border-line bg-white" style={{ height }}>
        <ReactFlow nodes={nodes} edges={edges} nodeTypes={nodeTypes} fitView fitViewOptions={{ padding: 0.15 }} minZoom={0.3} nodesConnectable={false} proOptions={{ hideAttribution: true }}>
          <Background color="#E3E8EF" gap={20} /><Controls showInteractive={false} />
        </ReactFlow>
      </div>
      <p className="mt-2 text-xs text-slate-500">Drag to pan, scroll to zoom. Edge colour shows how a claim relates to a record: blue supports, red contradicts, amber dashed is unverified.</p>
    </div>
  );
}
