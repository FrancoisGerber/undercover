import type { ClaimStatus } from "./api";
import { STATUS_LABELS } from "./format";

export function StatusPill({ status }: Readonly<{ status: ClaimStatus }>) {
  return <span className={`pill pill-${status}`}>{STATUS_LABELS[status]}</span>;
}
