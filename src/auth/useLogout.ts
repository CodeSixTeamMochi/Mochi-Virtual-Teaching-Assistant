import { useQueryClient } from "@tanstack/react-query";
import { iam } from "./iam";

export function useLogout() {
  const queries = useQueryClient();
  return async () => {
    queries.clear();
    if (!iam) return;
    try {
      await iam.signoutRedirect();
    } catch {
      await iam.removeUser();
      window.location.replace("/?logout=local");
    }
  };
}
