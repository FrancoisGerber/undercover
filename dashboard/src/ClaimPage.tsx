import { useCallback, useEffect, useState } from "react";
import {
  api,
  type ActivityStep,
  type ClaimDetail,
  type Customer,
  type Handler,
  type Plan,
  type Policy,
  type AddOn,
} from "./api";
import {
  date,
  errorMessage,
  humanize,
  money,
  OUTCOME_LABELS,
  time,
} from "./format";
import { StatusPill } from "./StatusPill";

interface PanelProps {
  readonly detail: ClaimDetail;
  readonly handlers: Handler[];
  readonly onSignedOff: (detail: ClaimDetail) => void;
}

export function ClaimPage({ claimId }: Readonly<{ claimId: string }>) {
  const [detail, setDetail] = useState<ClaimDetail | null>(null);
  const [steps, setSteps] = useState<ActivityStep[]>([]);
  const [handlers, setHandlers] = useState<Handler[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void Promise.all([
      api.claim(claimId),
      api.activity(claimId),
      api.handlers(),
    ])
      .then(([claim, activity, people]) => {
        if (!active) return;
        setDetail(claim);
        setSteps(activity);
        setHandlers(people);
      })
      .catch((reason: unknown) => {
        if (active) setError(errorMessage(reason));
      });
    return () => {
      active = false;
    };
  }, [claimId]);

  const status = detail?.claim.status;

  useEffect(() => {
    if (status !== "in_progress") return;
    const timer = setInterval(() => {
      void Promise.all([api.claim(claimId), api.activity(claimId)])
        .then(([claim, activity]) => {
          setDetail(claim);
          setSteps(activity);
        })
        .catch(() => {
          // Keep the claim and the steps already shown.
        });
    }, 2000);
    return () => {
      clearInterval(timer);
    };
  }, [claimId, status]);

  const handleSignedOff = useCallback(
    (updated: ClaimDetail) => {
      setDetail(updated);
      void api
        .activity(claimId)
        .then(setSteps)
        .catch(() => {
          // Keep the steps already shown.
        });
    },
    [claimId],
  );

  if (error !== null) {
    return (
      <p className="error" role="alert">
        {error}
      </p>
    );
  }

  if (detail === null) {
    return <p className="empty">Loading the claim...</p>;
  }

  const { claim, policy, customer, plan, add_ons: addOns } = detail;

  return (
    <section>
      <p className="breadcrumb">
        <a href="#/queue">Queue</a> /{" "}
        <span className="mono">{claim.claim_id}</span>
      </p>

      <div className="page-heading claim-heading">
        <div>
          <h1 className="mono">{claim.claim_id}</h1>
          <p className="lede">{claim.summary}</p>
        </div>
        <StatusPill status={claim.status} />
      </div>

      <div className="meta-strip">
        <span>{customer.name}</span>
        <span>{humanize(claim.claim_type)}</span>
        <span>Incident {date(claim.incident_date)}</span>
        <span>Submitted {date(claim.submitted_on)}</span>
        <span>
          Claimed{" "}
          <strong className="money">{money(claim.amount_claimed)}</strong>
        </span>
      </div>

      <div className="claim-grid">
        <div className="claim-main">
          <section className="panel">
            <h2>What happened</h2>
            <p>{claim.story}</p>
            <p className="muted">{claim.incident_location}</p>
          </section>

          <DecisionPanel
            detail={detail}
            handlers={handlers}
            onSignedOff={handleSignedOff}
          />

          <section className="panel">
            <h2>Items claimed</h2>
            <table>
              <thead>
                <tr>
                  <th>Item</th>
                  <th>Category</th>
                  <th>Amount</th>
                </tr>
              </thead>
              <tbody>
                {claim.items.map((item) => (
                  <tr key={item.description}>
                    <td>{item.description}</td>
                    <td>{humanize(item.category)}</td>
                    <td className="money">{money(item.amount)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="total">
              Total claimed{" "}
              <span className="money">{money(claim.amount_claimed)}</span>
            </p>
          </section>

          <section className="panel">
            <h2>Documents</h2>
            {claim.documents.map((document) => (
              <article key={document.name} className="document">
                <h3>
                  {document.name}{" "}
                  <span className="tag">{humanize(document.type)}</span>
                </h3>
                <p>{document.content}</p>
              </article>
            ))}
          </section>

          <ActivityPanel steps={steps} />
        </div>

        <aside className="claim-side">
          <PolicyPanel policy={policy} plan={plan} addOns={addOns} />
          <CustomerPanel customer={customer} />
        </aside>
      </div>
    </section>
  );
}

function DecisionPanel({ detail, handlers, onSignedOff }: PanelProps) {
  const decision = detail.decision;
  if (decision === null) {
    return (
      <section className="panel">
        <h2>Decision</h2>
        <p className="muted">
          The UnderCover Agent has not decided this claim yet.
        </p>
      </section>
    );
  }
  return (
    <section className="panel decision">
      <h2>Decision</h2>
      <div className="decision-line">
        <span className={`outcome outcome-${decision.outcome}`}>
          {OUTCOME_LABELS[decision.outcome]}
        </span>
        <span className="money big">{money(decision.payout)}</span>
      </div>
      <p className="explanation">{decision.explanation}</p>
      <p className="policy-section">{decision.policy_section}</p>
      <dl className="facts">
        <div>
          <dt>Recorded</dt>
          <dd>{time(decision.decided_at)}</dd>
        </div>
        {decision.paid_at !== null && (
          <div>
            <dt>Payment</dt>
            <dd>
              {money(decision.payout)} recorded {time(decision.paid_at)}
            </dd>
          </div>
        )}
        {decision.handler !== null && (
          <div>
            <dt>Signed off by</dt>
            <dd>{decision.handler.name}</dd>
          </div>
        )}
      </dl>
      {detail.claim.status === "awaiting_sign_off" && (
        <SignOffPanel
          claimId={detail.claim.claim_id}
          payout={decision.payout}
          handlers={handlers}
          onSignedOff={onSignedOff}
        />
      )}
    </section>
  );
}

function SignOffPanel({
  claimId,
  payout,
  handlers,
  onSignedOff,
}: Readonly<{
  claimId: string;
  payout: number;
  handlers: Handler[];
  onSignedOff: (detail: ClaimDetail) => void;
}>) {
  const [handlerId, setHandlerId] = useState("");
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const selected = handlerId || (handlers[0]?.handler_id ?? "");
  const handler = handlers.find((item) => item.handler_id === selected);

  async function signOff() {
    setBusy(true);
    setError(null);
    try {
      const updated = await api.signOff(claimId, selected);
      onSignedOff(updated);
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="sign-off">
      <p className="warning">
        Payment of {money(payout)} is blocked until a handler signs off.
      </p>
      <label htmlFor="handler">Handler</label>
      <select
        id="handler"
        value={selected}
        onChange={(event) => {
          setHandlerId(event.target.value);
        }}
      >
        {handlers.map((item) => (
          <option key={item.handler_id} value={item.handler_id}>
            {item.name}
          </option>
        ))}
      </select>
      {!confirming ? (
        <button
          type="button"
          disabled={selected === ""}
          onClick={() => {
            setConfirming(true);
          }}
        >
          Sign off and record payment
        </button>
      ) : (
        <div className="confirm">
          <p>
            Confirm {money(payout)} for {handler?.name ?? "this handler"}?
          </p>
          <div className="confirm-actions">
            <button
              type="button"
              disabled={busy || selected === ""}
              onClick={() => {
                void signOff();
              }}
            >
              {busy ? "Signing off..." : "Confirm sign-off"}
            </button>
            <button
              type="button"
              className="secondary"
              onClick={() => {
                setConfirming(false);
              }}
            >
              Cancel
            </button>
          </div>
        </div>
      )}
      {error !== null && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

function PolicyPanel({
  policy,
  plan,
  addOns,
}: Readonly<{
  policy: Policy;
  plan: Plan;
  addOns: AddOn[];
}>) {
  return (
    <section className="panel">
      <h2>Policy</h2>
      <p className="mono">{policy.policy_id}</p>
      <p>
        {plan.name} for {policy.travelers.join(", ")}
      </p>
      <dl className="facts">
        <div>
          <dt>Trip</dt>
          <dd>
            {policy.trip.destination}, {date(policy.trip.departs_on)} to{" "}
            {date(policy.trip.returns_on)}
          </dd>
        </div>
        <div>
          <dt>Trip cost</dt>
          <dd className="money">{money(policy.trip.trip_cost)}</dd>
        </div>
        <div>
          <dt>Bought</dt>
          <dd>{date(policy.purchased_on)}</dd>
        </div>
        <div>
          <dt>Deductible</dt>
          <dd className="money">{money(plan.deductible)}</dd>
        </div>
        <div>
          <dt>Per-item limit</dt>
          <dd className="money">{money(plan.per_item_limit)}</dd>
        </div>
      </dl>
      {addOns.length > 0 && (
        <ul className="add-ons">
          {addOns.map((addOn) => (
            <li key={addOn.add_on}>
              <strong>{addOn.name}</strong> {addOn.effect}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function CustomerPanel({ customer }: Readonly<{ customer: Customer }>) {
  return (
    <section className="panel">
      <h2>Customer</h2>
      <p>{customer.name}</p>
      <dl className="facts">
        <div>
          <dt>Email</dt>
          <dd>{customer.email}</dd>
        </div>
        <div>
          <dt>Phone</dt>
          <dd>{customer.phone}</dd>
        </div>
        <div>
          <dt>Customer since</dt>
          <dd>{date(customer.customer_since)}</dd>
        </div>
      </dl>
      <h3>Earlier claims</h3>
      {customer.previous_claims.length === 0 ? (
        <p className="muted">None.</p>
      ) : (
        <ul className="history">
          {customer.previous_claims.map((claim) => (
            <li key={claim.claim_id}>
              <span className="mono">{claim.claim_id}</span> {claim.summary} (
              {claim.outcome}, {money(claim.amount_paid)})
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function ActivityPanel({ steps }: Readonly<{ steps: ActivityStep[] }>) {
  return (
    <section className="panel">
      <h2>What the agent is doing</h2>
      {steps.length === 0 ? (
        <p className="muted">No steps recorded yet.</p>
      ) : (
        <ol className="activity">
          {steps.map((step) => (
            <li key={step.id}>
              <span className="activity-time mono">{time(step.at)}</span>
              {step.message}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
