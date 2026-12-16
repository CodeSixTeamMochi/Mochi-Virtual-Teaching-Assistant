import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const manager = vi.hoisted(() => ({ getUser: vi.fn(), removeUser: vi.fn() }));
vi.mock("oidc-client-ts", () => ({
  UserManager: vi.fn(() => manager),
  WebStorageStateStore: vi.fn(),
}));

describe("Mochi API client", () => {
  const request = vi.fn();
  beforeEach(() => {
    vi.resetModules();
    vi.stubEnv("VITE_IAM_AUTHORITY", "https://issuer.example");
    vi.stubEnv("VITE_IAM_CLIENT_ID", "test-client");
    vi.stubEnv("VITE_IAM_AUDIENCE", "https://mochi-api.example.com");
    vi.stubEnv("VITE_FLASK_API_URL", "http://localhost:5000");
    vi.stubGlobal("fetch", request);
    manager.getUser.mockResolvedValue({ access_token: "access", id_token: "identity" });
  });
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.unstubAllEnvs();
    vi.clearAllMocks();
  });

  it("targets the Flask audience at authorization and code exchange", async () => {
    const { UserManager } = await import("oidc-client-ts");
    vi.stubEnv("VITE_IAM_SCOPE", "openid mochi:access mochi:admin");
    const { adminScope } = await import("./iam");
    expect(adminScope).toBe("openid mochi:access mochi:admin");
    expect(UserManager).toHaveBeenCalledWith(expect.objectContaining({
      scope: "openid mochi:access",
      resource: "https://mochi-api.example.com",
      extraTokenParams: { resource: "https://mochi-api.example.com" },
    }));
  });

  it("uses the access token and preserves multipart uploads", async () => {
    const { apiFetch } = await import("./iam");
    const body = new FormData();
    request.mockResolvedValue({ status: 200 });
    await apiFetch("/api/chat-with-mochi", { method: "POST", body });
    const [url, options] = request.mock.calls[0];
    expect(url.href).toBe("http://localhost:5000/api/chat-with-mochi");
    expect(options.headers.get("Authorization")).toBe("Bearer access");
    expect(options.headers.has("Content-Type")).toBe(false);
    expect(options.body).toBe(body);
    expect(options.redirect).toBe("error");
  });

  it("never sends credentials to another origin or outside the API", async () => {
    const { apiFetch } = await import("./iam");
    for (const path of ["https://other.example/api/users", "//other.example/api", "/api/../private"]) {
      await expect(apiFetch(path)).rejects.toThrow("destination");
    }
    expect(request).not.toHaveBeenCalled();
  });

  it("stops expired sessions before making a request", async () => {
    const { apiFetch } = await import("./iam");
    manager.getUser.mockResolvedValue({ access_token: "expired", expired: true });
    await expect(apiFetch("/api/students")).rejects.toThrow("sign in");
    expect(request).not.toHaveBeenCalled();
    expect(manager.removeUser).toHaveBeenCalledOnce();
  });

  it("distinguishes denied access from an invalid session", async () => {
    const { apiFetch } = await import("./iam");
    request.mockResolvedValueOnce({ status: 403 }).mockResolvedValueOnce({ status: 401 });
    await expect(apiFetch("/api/auth/me")).rejects.toThrow("denied");
    expect(manager.removeUser).not.toHaveBeenCalled();
    await expect(apiFetch("/api/auth/me")).rejects.toThrow("expired");
    expect(manager.removeUser).toHaveBeenCalledOnce();
  });
});
