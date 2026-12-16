import { cleanup, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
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

describe("teacher-only routes", () => {
  afterEach(() => {
    cleanup();
    vi.resetAllMocks();
    auth.isAuthenticated = true;
  });

  it("redirects anonymous visitors without loading any data", () => {
    auth.isAuthenticated = false;
    openPrivatePage();
    expect(screen.getByText("Login")).toBeInTheDocument();
    expect(apiFetch).not.toHaveBeenCalled();
  });

  it("requires the approved profile before mounting the page", async () => {
    vi.mocked(apiFetch).mockResolvedValue(new Response());
    openPrivatePage();
    expect(screen.queryByText("Roster")).toBeNull();
    expect(await screen.findByText("Roster")).toBeInTheDocument();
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
