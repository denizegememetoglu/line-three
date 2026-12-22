/** The signs are drawn so they are as heavy as the type and never depend on a font having the glyph. */
export function Sign({ slipped }: { slipped: boolean }) {
  return (
    <svg className="sign-svg" viewBox="0 0 24 24" aria-hidden="true" data-sign={slipped ? "ne" : "eq"}>
      <path d="M3 8.5h18M3 15.5h18" />
      {slipped && <path d="M16.5 2.5l-9 19" />}
    </svg>
  );
}

export function Mark({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <rect width="64" height="64" fill="#1b1220" />
      <rect x="8" y="14" width="40" height="14" fill="#ff9e96" />
      <rect x="20" y="36" width="40" height="14" fill="#dc69a8" />
    </svg>
  );
}
