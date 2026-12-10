import { Link, useParams } from "react-router-dom";
import { Download } from "lucide-react";
import { Btn, PageHeader } from "../ui";
import { api } from "../api";

export default function Report() {
  const { id } = useParams(); const url = api.reportUrl(id!);
  return (
    <>
      <PageHeader title="Case report" sub={<>Case <Link className="text-brand hover:underline" to={`/cases/${id}`}>{id}</Link>. Generated from the latest recorded investigation. Simulations are listed separately and excluded from findings.</>}
        actions={<a href={url} download={`ResolveAI-${id}.pdf`}><Btn><Download className="h-4 w-4" />Download PDF</Btn></a>} />
      <div className="card overflow-hidden"><iframe title="Case report PDF" src={url} className="h-[78vh] w-full" /></div>
      <p className="mt-3 text-xs text-slate-500">If the preview is blank your browser may block embedded PDFs. Use Download PDF.</p>
    </>
  );
}
