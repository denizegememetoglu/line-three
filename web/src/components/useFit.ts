import { useLayoutEffect, type RefObject } from "react";

/**
 * Long lines shrink, all by the same factor so the rows keep one size: sets --fit on the container from the
 * widest `[data-fit]` child compared with the room its parent has.
 */
export function useFit(ref: RefObject<HTMLElement | null>) {
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    let frame = 0;
    const measure = () => {
      el.style.setProperty("--fit", "1");
      let fit = 1;
      el.querySelectorAll<HTMLElement>("[data-fit]").forEach((child) => {
        const room = child.parentElement!.clientWidth;
        const need = child.getBoundingClientRect().width;
        if (room > 0 && need > room) fit = Math.min(fit, room / need);
      });
      el.style.setProperty("--fit", String(Math.max(0.45, Math.floor(fit * 98) / 100)));
    };
    const later = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(measure);
    };
    measure();
    const resize = new ResizeObserver(later);
    resize.observe(el);
    const changes = new MutationObserver(later);
    changes.observe(el, { childList: true, subtree: true, characterData: true });
    void document.fonts?.ready.then(later);
    return () => {
      cancelAnimationFrame(frame);
      resize.disconnect();
      changes.disconnect();
    };
  }, [ref]);
}
