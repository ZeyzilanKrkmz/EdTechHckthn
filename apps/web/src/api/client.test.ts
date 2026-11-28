import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, request } from "./client";

afterEach(() => vi.unstubAllGlobals());

function hangingFetch() {
  return vi.fn(
    (_url: string, init?: RequestInit) =>
      new Promise<Response>((_resolve, reject) => {
        init?.signal?.addEventListener("abort", () => reject(init.signal?.reason));
      }),
  );
}

describe("request", () => {
  it("turns a timeout into ApiError kind=timeout", async () => {
    vi.stubGlobal("fetch", hangingFetch());
    const err = await request("/api/simulation/chat", { timeoutMs: 20 }).catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).kind).toBe("timeout");
  });

  it("turns a network failure into ApiError kind=network", async () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.reject(new TypeError("failed"))));
    const err = await request("/api/x").catch((e) => e);
    expect((err as ApiError).kind).toBe("network");
  });

  it("keeps the HTTP status on non-ok responses", async () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.resolve(new Response("{}", { status: 422 }))));
    const err = await request("/api/x").catch((e) => e);
    expect((err as ApiError).status).toBe(422);
    expect((err as ApiError).kind).toBe("http");
  });
});
