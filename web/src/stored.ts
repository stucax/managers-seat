import { useState } from "react";

/** A yes-or-no choice that the browser remembers. */
export function useStored(key: string): [boolean, () => void] {
  const [on, setOn] = useState(() => {
    try {
      return localStorage.getItem(key) !== null;
    } catch {
      return false; // storage blocked
    }
  });

  function toggle() {
    setOn(!on);
    try {
      if (on) localStorage.removeItem(key);
      else localStorage.setItem(key, "yes");
    } catch {
      // Storage blocked: the choice lasts until the page is left.
    }
  }

  return [on, toggle];
}
