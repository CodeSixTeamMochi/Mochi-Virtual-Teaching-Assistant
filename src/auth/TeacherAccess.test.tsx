import { cleanup, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { rememberSignInRole } from "./signInRole";
import { TeacherAccess } from "./TeacherAccess";
import { apiFetch, TeacherAccessDenied } from "./iam";

const auth = vi.hoisted(() => ({ isAuthenticated: true }));
vi.mock("react-oidc-context", () => ({ useAuth: () => auth }));
vi.mock("./iam", () => ({ apiFetch: vi.fn(), TeacherAccessDenied: class extends Error {} }));

function openPrivatePage() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={["/students"]} future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
        <Routes>
          <Route path="/" element={<p>Login</p>} />
          <Route element={<TeacherAccess />}>
            <Route path="/students" element={<p>Roster</p>} />
          </Route>
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("role-specific sign in", () => {
  afterEach(() => {
    cleanup();
    sessionStorage.clear();
    vi.resetAllMocks();
    auth.isAuthenticated = true;
  });

  it("redirects anonymous visitors without loading any data", () => {
    auth.isAuthenticated = false;
    openPrivatePage();
    expect(screen.getByText("Login")).toBeInTheDocument();
    expect(apiFetch).not.toHaveBeenCalled();
  });

  it.each(["teacher", "admin"])("allows %s on the matching sign-in path", async role => {
    rememberSignInRole({ requestedRole: role });
    vi.mocked(apiFetch).mockResolvedValue(new Response(JSON.stringify({ role })));
    openPrivatePage();
    expect(screen.queryByText("Roster")).toBeNull();
    expect(await screen.findByText("Roster")).toBeInTheDocument();
  });

  it.each([
    ["admin", "teacher", "reserved for administrators"],
    ["teacher", "admin", "choose Admin sign in"],
    [undefined, "teacher", "choose the sign-in option"],
  ])("blocks %s sign in with a %s profile even after reload", async (requestedRole, role, message) => {
    rememberSignInRole({ requestedRole });
    vi.mocked(apiFetch).mockImplementation(async () => new Response(JSON.stringify({ role })));
    for (let attempt = 0; attempt < 2; attempt++) {
      openPrivatePage();
      expect(await screen.findByRole("alert")).toHaveTextContent(message!);
      expect(screen.queryByText("Roster")).toBeNull();
      cleanup();
    }
  });

  it("denies an unprovisioned user without offering signup", async () => {
    vi.mocked(apiFetch).mockRejectedValue(new TeacherAccessDenied());
    openPrivatePage();
    expect(await screen.findByText(/Access denied/)).toBeInTheDocument();
    expect(screen.queryByText("Roster")).toBeNull();
    expect(screen.getByRole("button", { name: "Sign out" })).toBeInTheDocument();
    expect(screen.queryByText(/sign up/i)).toBeNull();
  });
});
