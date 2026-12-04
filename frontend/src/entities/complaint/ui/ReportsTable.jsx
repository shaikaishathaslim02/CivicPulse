import { ArrowRight, Wrench } from "lucide-react";
import { categoryLabels } from "../model";
import { StatusPill } from "./StatusPill";

const relativeTime = (value) => {
  if (!value) return "Recently";
  const hours = Math.max(0, Math.floor((Date.now() - new Date(value).getTime()) / 3_600_000));
  return hours < 1 ? "Just now" : hours < 24 ? `${hours}h ago` : `${Math.floor(hours / 24)}d ago`;
};

export function ReportsTable({ complaints, onSelect, compact = false }) {
  const rows = compact ? complaints.slice(0, 5) : complaints;
  return <div className="table-scroll"><table className="reports-table"><thead><tr><th>Issue</th><th>Location</th><th>Priority</th><th>Status</th><th>Reported</th><th /></tr></thead><tbody>
    {rows.map((item) => <tr key={item.id} onClick={() => onSelect(item)} tabIndex="0" onKeyDown={(event) => event.key === "Enter" && onSelect(item)}>
      <td><div className="issue-cell"><span className={`issue-icon ${item.category}`}><Wrench size={15} /></span><span><b>{item.title}</b><small>CP-{item.id} · {categoryLabels[item.category] || item.category}</small></span></div></td>
      <td className="location-cell">{item.address || "Location shared"}</td><td><span className={`priority-value ${item.priority_score >= 80 ? "high" : ""}`}>{item.priority_score ?? "—"}<small>/100</small></span></td>
      <td><StatusPill status={item.status} /></td><td className="time-cell">{relativeTime(item.created_at)}</td><td><button className="icon-button row-more" aria-label={`Open ${item.title}`} onClick={(event) => { event.stopPropagation(); onSelect(item); }}><ArrowRight size={16} /></button></td>
    </tr>)}
    {rows.length === 0 && <tr><td className="empty-row" colSpan="6">No reports match this view.</td></tr>}
  </tbody></table></div>;
}