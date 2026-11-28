import { useEffect, useState } from "react";
import { api, type ClaimStatus, type QueueClaim } from "./api";
import { date, errorMessage, humanize, money, STATUS_LABELS } from "./format";
import { StatusPill } from "./StatusPill";

const FILTERS: (ClaimStatus | "all")[] = [
  "all",
  "waiting",
  "in_progress",
  "awaiting_sign_off",
  "decided",
];

function count(claims: QueueClaim[], status: ClaimStatus | "all"): number {
  if (status === "all") {
    return claims.length;
  }
  return claims.filter((claim) => claim.status === status).length;
}

export function QueuePage() {
  const [claims, setClaims] = useState<QueueClaim[]>([]);
  const [filter, setFilter] = useState<ClaimStatus | "all">("all");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void api
      .queue()
      .then((queue) => {
        if (active) setClaims(queue);
      })
      .catch((reason: unknown) => {
        if (active) setError(errorMessage(reason));
      });
    return () => {
      active = false;
    };
  }, []);

  const shown =
    filter === "all"
      ? claims
      : claims.filter((claim) => claim.status === filter);

  return (
    <section>
      <div className="page-heading">
        <div>
          <h1>Claims queue</h1>
          <p className="lede">
            Every claim in the queue, in order. The UnderCover Agent works the
            waiting claims and records its decision on each.
          </p>
        </div>
      </div>

      <div className="filters" role="group" aria-label="Filter by status">
        {FILTERS.map((status) => (
          <button
            key={status}
            type="button"
            data-testid={`filter-${status}`}
            className={filter === status ? "filter active" : "filter"}
            aria-pressed={filter === status}
            onClick={() => {
              setFilter(status);
            }}
          >
            {status === "all" ? "All" : STATUS_LABELS[status]}
            <span className="count">{count(claims, status)}</span>
          </button>
        ))}
      </div>

      {error !== null && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {error === null && claims.length === 0 && (
        <p className="empty">Loading the queue...</p>
      )}

      {claims.length > 0 && (
        <div className="panel table-panel">
          <table>
            <thead>
              <tr>
                <th>Claim</th>
                <th>Customer</th>
                <th className="col-type">Type</th>
                <th>Claimed</th>
                <th className="col-submitted">Submitted</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((claim) => (
                <tr key={claim.claim_id} data-testid="claim-row">
                  <td>
                    <a
                      className="claim-link mono"
                      href={`#/claims/${encodeURIComponent(claim.claim_id)}`}
                    >
                      {claim.claim_id}
                    </a>
                  </td>
                  <td>{claim.customer_name}</td>
                  <td className="col-type">{humanize(claim.claim_type)}</td>
                  <td className="money">{money(claim.amount_claimed)}</td>
                  <td className="col-submitted">{date(claim.submitted_on)}</td>
                  <td>
                    <StatusPill status={claim.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {shown.length === 0 && (
            <p className="empty">No claims with this status.</p>
          )}
        </div>
      )}
    </section>
  );
}
