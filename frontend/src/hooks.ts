import { useEffect } from "react";

/** Sets the browser tab title for a page: "Expenses | Mintly". */
export function useTitle(title: string) {
  useEffect(() => {
    document.title = title ? `${title} | Mintly` : "Mintly";
  }, [title]);
}
