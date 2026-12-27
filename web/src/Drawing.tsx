import { Cascade, type CascadeProps } from "./Cascade";
import { IsoCascade } from "./IsoCascade";
import { useStored } from "./stored";

/** The cascade in 3D, or flat for those who prefer it. Both show the same frames. */
export function Drawing(props: CascadeProps) {
  const [flat, change] = useStored("managers-seat-flat");
  return (
    <div className="drawing">
      {flat ? <Cascade {...props} /> : <IsoCascade {...props} />}
      <button type="button" onClick={change}>
        {flat ? "See the 3D drawing" : "See the flat drawing"}
      </button>
    </div>
  );
}
