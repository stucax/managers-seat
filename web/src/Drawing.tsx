import { useState } from "react";
import { Cascade, type CascadeProps } from "./Cascade";
import { IsoCascade } from "./IsoCascade";

const FLAT = "managers-seat-flat";

function prefersFlat(): boolean {
  try {
    return localStorage.getItem(FLAT) !== null;
  } catch {
    return false; // storage blocked
  }
}

/** The cascade in 3D, or flat for those who prefer it. Both show the same frames. */
export function Drawing(props: CascadeProps) {
  const [flat, setFlat] = useState(prefersFlat);

  function change() {
    setFlat(!flat);
    try {
      if (flat) localStorage.removeItem(FLAT);
      else localStorage.setItem(FLAT, "yes");
    } catch {
      // Storage blocked: the choice lasts until the page is left.
    }
  }

  return (
    <div className="drawing">
      {flat ? <Cascade {...props} /> : <IsoCascade {...props} />}
      <button type="button" onClick={change}>
        {flat ? "See the 3D drawing" : "See the flat drawing"}
      </button>
    </div>
  );
}
