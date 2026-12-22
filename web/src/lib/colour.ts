// Colour is the value: one warm family, orchid to butter, lightness rising strictly with the value.
export type Oklch = readonly [number, number, number];

export const INK = "#1b1220";

const mix = (t: number): Oklch => [0.625 + 0.315 * t, 0.15 - 0.055 * t, (340 + 95 * t) % 360];

export const css = ([l, c, h]: Oklch): string => `oklch(${l.toFixed(4)} ${c.toFixed(4)} ${h.toFixed(2)})`;

/** For problems without numbers. */
export const FLAT = {
  same: [0.83, 0.1, 48],
  ne: [0.66, 0.15, 350],
  unread: [0.78, 0, 0],
} as const satisfies Record<string, Oklch>;

/**
 * Colour for every value of one table. Values are placed by rank, not by size, so one huge value cannot
 * squeeze all the others into the same colour. Between two known values the colour is interpolated.
 */
export function scaleFor(values: number[]): (v: number) => Oklch {
  const u = [...new Set(values.filter(Number.isFinite))].sort((a, b) => a - b);
  return (v) => {
    if (u.length < 2 || !Number.isFinite(v)) return mix(0.6);
    if (v <= u[0]!) return mix(0);
    if (v >= u[u.length - 1]!) return mix(1);
    let k = 0;
    while (u[k + 1]! < v) k++;
    return mix((k + (v - u[k]!) / (u[k + 1]! - u[k]!)) / (u.length - 1));
  };
}

/** Engine values arrive as strings such as "12", "-1/3" or "2.5". */
export function parseValue(s: string): number {
  const [n, d] = s.split("/");
  return d === undefined ? Number(n) : Number(n) / Number(d);
}

/** Value of a column at a fractional position between two sample points. */
export function at(column: number[], pos: number): number {
  const lo = Math.max(0, Math.min(column.length - 2, Math.floor(pos)));
  const f = Math.max(0, Math.min(1, pos - lo));
  return column.length < 2 ? column[0]! : column[lo]! * (1 - f) + column[lo + 1]! * f;
}
