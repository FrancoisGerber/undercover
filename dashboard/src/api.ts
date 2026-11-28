export type ClaimStatus =
  "waiting" | "in_progress" | "awaiting_sign_off" | "decided";

export type DecisionOutcome = "approve" | "decline" | "refer";

export interface QueueClaim {
  claim_id: string;
  queue_position: number;
  status: ClaimStatus;
  customer_name: string;
  claim_type: string;
  summary: string;
  amount_claimed: number;
  submitted_on: string;
  outcome: DecisionOutcome | null;
  payout: number | null;
}

export interface ClaimItem {
  description: string;
  category: string;
  amount: number;
}

export interface ClaimDocument {
  name: string;
  type: string;
  content: string;
}

export interface Claim {
  claim_id: string;
  policy_id: string;
  customer_id: string;
  claim_type: string;
  submitted_on: string;
  incident_date: string;
  incident_location: string;
  summary: string;
  story: string;
  items: ClaimItem[];
  amount_claimed: number;
  documents: ClaimDocument[];
  status: ClaimStatus;
  queue_position: number;
}

export interface Trip {
  destination: string;
  departs_on: string;
  returns_on: string;
  trip_cost: number;
}

export interface Policy {
  policy_id: string;
  customer_id: string;
  plan: string;
  add_ons: string[];
  purchased_on: string;
  sold_through: string;
  trip: Trip;
  travelers: string[];
  status: string;
}

export interface PreviousClaim {
  claim_id: string;
  filed_on: string;
  incident_date: string;
  claim_type: string;
  summary: string;
  outcome: string;
  amount_paid: number;
}

export interface Address {
  street: string;
  city: string;
  state: string;
  zip: string;
}

export interface Customer {
  customer_id: string;
  name: string;
  email: string;
  phone: string;
  date_of_birth: string;
  address: Address;
  customer_since: string;
  previous_claims: PreviousClaim[];
}

export interface Plan {
  plan: string;
  name: string;
  trip_cancellation_max: number;
  trip_delay_waiting_hours: number;
  trip_delay_max: number;
  baggage_delay_waiting_hours: number;
  baggage_delay_max: number;
  baggage_max: number;
  per_item_limit: number;
  passport_max: number;
  emergency_medical_max: number;
  deductible: number;
}

export interface AddOn {
  add_on: string;
  name: string;
  effect: string;
  electronics_per_item_limit?: number;
}

export interface Handler {
  handler_id: string;
  name: string;
  role: string;
  email: string;
  can_approve_over_limit: boolean;
}

export interface Decision {
  claim_id: string;
  outcome: DecisionOutcome;
  payout: number;
  explanation: string;
  policy_section: string;
  decided_at: string;
  sign_off_handler_id: string | null;
  signed_off_at: string | null;
  paid_at: string | null;
  handler: Handler | null;
}

export interface ClaimDetail {
  claim: Claim;
  policy: Policy;
  customer: Customer;
  plan: Plan;
  add_ons: AddOn[];
  decision: Decision | null;
}

export interface ActivityStep {
  id: number;
  message: string;
  at: string;
}

const HTTP_ERROR = 400;

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(path);
  if (response.status >= HTTP_ERROR) {
    throw new Error(`The backend returned ${response.status.toString()}`);
  }
  return (await response.json()) as T;
}

async function postJson<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (response.status >= HTTP_ERROR) {
    throw new Error(`The backend returned ${response.status.toString()}`);
  }
  return (await response.json()) as T;
}

export const api = {
  queue: () => getJson<QueueClaim[]>("/api/claims"),
  claim: (claimId: string) =>
    getJson<ClaimDetail>(`/api/claims/${encodeURIComponent(claimId)}`),
  activity: (claimId: string) =>
    getJson<ActivityStep[]>(
      `/api/claims/${encodeURIComponent(claimId)}/activity`,
    ),
  instructions: () =>
    getJson<{ text: string }>("/api/agent/instructions").then(
      (reply) => reply.text,
    ),
  handlers: () => getJson<Handler[]>("/api/handlers"),
  signOff: (claimId: string, handlerId: string) =>
    postJson<ClaimDetail>(
      `/api/claims/${encodeURIComponent(claimId)}/sign-off`,
      { handler_id: handlerId },
    ),
};
