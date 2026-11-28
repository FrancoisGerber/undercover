import type {
  ActivityStep,
  ClaimDetail,
  Decision,
  Handler,
  QueueClaim,
} from "./api";

export const sampleQueue: QueueClaim[] = [
  {
    claim_id: "CLM-1001",
    queue_position: 0,
    status: "waiting",
    customer_name: "Maya Patel",
    claim_type: "trip_delay",
    summary: "Flight home canceled by the airline, rebooked the next morning",
    amount_claimed: 420,
    submitted_on: "2026-06-24",
    outcome: null,
    payout: null,
  },
  {
    claim_id: "CLM-1002",
    queue_position: 1,
    status: "awaiting_sign_off",
    customer_name: "Tom Becker",
    claim_type: "baggage",
    summary: "Camera and lenses taken from a hotel room",
    amount_claimed: 1150,
    submitted_on: "2026-07-20",
    outcome: "approve",
    payout: 1100,
  },
  {
    claim_id: "CLM-1003",
    queue_position: 2,
    status: "decided",
    customer_name: "Ana Silva",
    claim_type: "trip_delay",
    summary: "Missed connection after a crew shortage",
    amount_claimed: 180,
    submitted_on: "2026-07-02",
    outcome: "decline",
    payout: 0,
  },
];

export const sampleDecision: Decision = {
  claim_id: "CLM-1001",
  outcome: "approve",
  payout: 420,
  explanation:
    "The flight was canceled for a crew problem and the delay passed the Premium waiting period. The hotel, meals and taxis are covered during the delay.",
  policy_section: "Section 3: Trip Delay",
  decided_at: "2026-07-01T10:30:00+00:00",
  sign_off_handler_id: null,
  signed_off_at: null,
  paid_at: "2026-07-01T10:31:00+00:00",
  handler: null,
};

export const sampleHandlers: Handler[] = [
  {
    handler_id: "HND-01",
    name: "Dana Whitfield",
    role: "Senior Claims Handler",
    email: "dana.whitfield@undercover.example",
    can_approve_over_limit: true,
  },
  {
    handler_id: "HND-02",
    name: "Marcus Oyelaran",
    role: "Claims Handler",
    email: "marcus.oyelaran@undercover.example",
    can_approve_over_limit: true,
  },
];

export const sampleActivity: ActivityStep[] = [
  { id: 1, message: "Started the claim", at: "2026-07-01T10:29:00+00:00" },
  { id: 2, message: "Reading the claim", at: "2026-07-01T10:29:05+00:00" },
  {
    id: 3,
    message: "Reading the policy wording",
    at: "2026-07-01T10:29:20+00:00",
  },
];

export const sampleDetail: ClaimDetail = {
  claim: {
    claim_id: "CLM-1001",
    policy_id: "POL-2001",
    customer_id: "CUS-3001",
    claim_type: "trip_delay",
    submitted_on: "2026-06-24",
    incident_date: "2026-06-18",
    incident_location: "Rome, Italy",
    summary: "Flight home canceled by the airline, rebooked the next morning",
    story:
      "My flight home from Rome was canceled by Meridian Air because of a crew problem. The next seat was the following morning, so I booked a hotel near the airport and claimed the hotel, meals and taxis.",
    items: [
      {
        description: "Airport hotel, one night",
        category: "accommodation",
        amount: 245,
      },
      { description: "Dinner and breakfast", category: "meals", amount: 95 },
      {
        description: "Taxis between the airport and the hotel",
        category: "transport",
        amount: 80,
      },
    ],
    amount_claimed: 420,
    documents: [
      {
        name: "Meridian Air cancellation notice",
        type: "carrier_report",
        content: "Flight MA 611 was canceled because of crew availability.",
      },
      {
        name: "Hotel receipt",
        type: "receipt",
        content: "One night at Hotel Aurelia. Total paid: $245.00.",
      },
      {
        name: "Meal receipts",
        type: "receipt",
        content: "Dinner $62.00 and breakfast $33.00. Total: $95.00.",
      },
      {
        name: "Taxi receipts",
        type: "receipt",
        content: "Two taxis, $40.00 each. Total: $80.00.",
      },
    ],
    status: "in_progress",
    queue_position: 0,
  },
  policy: {
    policy_id: "POL-2001",
    customer_id: "CUS-3001",
    plan: "premium",
    add_ons: [],
    purchased_on: "2026-04-22",
    sold_through: "Meridian Air checkout",
    trip: {
      destination: "Rome, Italy",
      departs_on: "2026-06-10",
      returns_on: "2026-06-18",
      trip_cost: 3100,
    },
    travelers: ["Maya Patel"],
    status: "active",
  },
  customer: {
    customer_id: "CUS-3001",
    name: "Maya Patel",
    email: "maya.patel@example.com",
    phone: "+1 201 555 0143",
    date_of_birth: "1988-03-14",
    address: {
      street: "48 Wayne Street, Apt 5C",
      city: "Jersey City",
      state: "NJ",
      zip: "07302",
    },
    customer_since: "2023-04-11",
    previous_claims: [
      {
        claim_id: "CLM-0412",
        filed_on: "2024-08-19",
        incident_date: "2024-08-09",
        claim_type: "baggage_delay",
        summary: "Checked bag arrived 30 hours late in Lisbon",
        outcome: "approved",
        amount_paid: 140,
      },
    ],
  },
  plan: {
    plan: "premium",
    name: "UnderCover Premium",
    trip_cancellation_max: 5000,
    trip_delay_waiting_hours: 6,
    trip_delay_max: 800,
    baggage_delay_waiting_hours: 12,
    baggage_delay_max: 300,
    baggage_max: 1500,
    per_item_limit: 300,
    passport_max: 250,
    emergency_medical_max: 100000,
    deductible: 50,
  },
  add_ons: [],
  decision: sampleDecision,
};
