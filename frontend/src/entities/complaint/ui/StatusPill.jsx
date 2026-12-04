import { statusLabels } from "../model";

const tones = {
  submitted: "neutral", triaged: "amber", assigned: "blue", in_progress: "blue",
  repair_submitted: "violet", resolved: "green", disputed: "red", reopened: "amber", rejected: "neutral",
};

export function StatusPill({ status }) {
  return <span className={`status-pill ${tones[status] || "neutral"}`}><i />{statusLabels[status] || status?.replaceAll("_", " ") || "Submitted"}</span>;
}