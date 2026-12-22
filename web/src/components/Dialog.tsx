import { useEffect, useRef, type ReactNode } from "react";

interface Props {
  open: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
  wide?: boolean;
}

/** Native <dialog>: gives a focus trap, Esc to close and inert background for free. */
export function Dialog({ open, onClose, title, children, wide }: Props) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) d.showModal();
    if (!open && d.open) d.close();
  }, [open]);
  return (
    <dialog
      ref={ref}
      aria-label={title}
      onClose={onClose}
      onClick={(e) => {
        if (e.target === ref.current) onClose();
      }}
      className={`panel m-auto w-[calc(100%-1.5rem)] ${wide ? "max-w-2xl" : "max-w-lg"}`}
    >
      <div className="max-h-[85vh] overflow-y-auto p-5 sm:p-7">
        <div className="mb-4 flex items-start justify-between gap-4">
          <h2 className="display text-3xl">{title}</h2>
          <button type="button" className="btn btn-ghost btn-sm" onClick={onClose} aria-label={`Close ${title}`}>
            Close
          </button>
        </div>
        {children}
      </div>
    </dialog>
  );
}
