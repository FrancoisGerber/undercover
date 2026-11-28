import { afterEach, expect, it, vi } from "vitest";
import { api } from "./api";

function reply(body: unknown, status = 200) {
  return vi.fn().mockImplementation(() =>
    Promise.resolve(
      new Response(JSON.stringify(body), {
        status,
        headers: { "Content-Type": "application/json" },
      }),
    ),
  );
}

afterEach(() => {
  vi.unstubAllGlobals();
});

it("reads the queue and one claim", async () => {
  const fetchMock = reply([{ claim_id: "CLM-1001" }]);
  vi.stubGlobal("fetch", fetchMock);
  await api.queue();
  expect(fetchMock).toHaveBeenCalledWith("/api/claims");

  fetchMock.mockResolvedValue(
    new Response(JSON.stringify({ claim: { claim_id: "CLM-1001" } }), {
      status: 200,
    }),
  );
  await api.claim("CLM-1001");
  expect(fetchMock).toHaveBeenCalledWith("/api/claims/CLM-1001");
});

it("reads activity, handlers and instructions", async () => {
  const fetchMock = reply([]);
  vi.stubGlobal("fetch", fetchMock);

  await api.activity("CLM-1001");
  expect(fetchMock).toHaveBeenCalledWith("/api/claims/CLM-1001/activity");

  await api.handlers();
  expect(fetchMock).toHaveBeenCalledWith("/api/handlers");

  fetchMock.mockResolvedValue(
    new Response(JSON.stringify({ text: "Instructions" }), { status: 200 }),
  );
  await expect(api.instructions()).resolves.toBe("Instructions");
});

it("signs a claim off", async () => {
  const fetchMock = reply({ claim: { claim_id: "CLM-1001" } });
  vi.stubGlobal("fetch", fetchMock);
  await api.signOff("CLM-1001", "HND-01");
  expect(fetchMock).toHaveBeenCalledWith(
    "/api/claims/CLM-1001/sign-off",
    expect.objectContaining({
      method: "POST",
      body: JSON.stringify({ handler_id: "HND-01" }),
    }),
  );
});

it("reports a failed request", async () => {
  vi.stubGlobal("fetch", reply({ detail: "missing" }, 404));
  await expect(api.queue()).rejects.toThrow("The backend returned 404");
  await expect(api.signOff("CLM-1001", "HND-01")).rejects.toThrow(
    "The backend returned 404",
  );
});
