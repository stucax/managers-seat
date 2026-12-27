import { useEffect, type DependencyList, type RefObject } from "react";

/** On a phone the drawing is taller than the screen: follow the cash down it. */
export function useFollowCash(active: boolean, deps: DependencyList) {
  useEffect(() => {
    const now = document.querySelector(".now");
    if (!active || !now || getComputedStyle(now).position !== "sticky") return;
    const part = document.querySelector(".tank.active, .gate.active") ?? document.querySelector(".cascade .part");
    if (!part) return;
    const box = part.getBoundingClientRect();
    const top = now.getBoundingClientRect().height;
    if (box.top > now.getBoundingClientRect().bottom && box.bottom < innerHeight - 24) return;
    const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    scrollBy({ top: box.top + box.height / 2 - (top + innerHeight) / 2, behavior: calm ? "auto" : "smooth" });
  }, [active, ...deps]);
}

/** On a phone the panel is a sheet over the drawing: keep the chosen part above it. */
export function useKeepPartVisible(opener: RefObject<Element | null>, deps: DependencyList) {
  useEffect(() => {
    const panel = document.querySelector(".panel");
    const part = opener.current;
    if (!panel || !part?.classList.contains("part") || getComputedStyle(panel).position !== "fixed") return;
    const top = document.querySelector(".now")!.getBoundingClientRect().height;
    const middle = (top + panel.getBoundingClientRect().top) / 2;
    const box = part.getBoundingClientRect();
    scrollBy({ top: box.top + box.height / 2 - middle });
  }, deps);
}

// Long enough to read the sentence.
export const readingTime = (text: string) => 900 + text.length * 30;
