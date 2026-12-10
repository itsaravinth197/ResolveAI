export class ApiError extends Error {}

async function req(path: string, init?: RequestInit): Promise<any> {
  let res: Response;
  try {
    res = await fetch("/api" + path, init);
  } catch {
    throw new ApiError("Cannot reach the ResolveAI API. Start the backend (uvicorn app.main:app --port 8000) and retry.");
  }
  if (!res.ok) {
    let msg = res.statusText;
    try {
      const j = await res.json();
      msg = typeof j.detail === "string" ? j.detail : Array.isArray(j.detail) ? j.detail.map((d: any) => `${(d.loc || []).slice(1).join(".")}: ${d.msg}`).join("; ") : msg;
    } catch {}
    throw new ApiError(msg);
  }
  return res.status === 204 ? null : res.json();
}
const json = (method: string, body?: any): RequestInit => ({ method, headers: { "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });

export const api = {
  health: () => req("/health"),
  dashboard: () => req("/dashboard"),
  samples: () => req("/samples"),
  loadSample: (id: string, investigate = false) => req(`/samples/${id}/load?investigate=${investigate}`, json("POST")),
  cases: () => req("/cases"),
  getCase: (id: string) => req(`/cases/${id}`),
  createCase: (c: any) => req("/cases", json("POST", c)),
  updateCase: (id: string, c: any) => req(`/cases/${id}`, json("PUT", c)),
  deleteCase: (id: string) => req(`/cases/${id}`, json("DELETE")),
  investigate: (id: string) => req(`/cases/${id}/investigate`, json("POST")),
  addEvidence: (id: string, e: any) => req(`/cases/${id}/evidence`, json("POST", e)),
  upload: (id: string, file: File, kind: string) => {
    const f = new FormData(); f.append("file", file); f.append("kind", kind);
    return req(`/cases/${id}/documents`, { method: "POST", body: f });
  },
  templates: () => req("/whatif/templates"),
  whatif: (id: string, selections: any[]) => req(`/cases/${id}/whatif`, json("POST", { selections })),
  review: (id: string, b: any) => req(`/cases/${id}/review`, json("POST", b)),
  audit: (id: string) => req(`/cases/${id}/audit`),
  runs: (id: string) => req(`/cases/${id}/investigations`),
  reportUrl: (id: string) => `/api/cases/${id}/report.pdf`,
};
