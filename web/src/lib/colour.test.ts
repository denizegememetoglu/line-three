import { describe, expect, it } from "vitest";
import { at, FLAT, INK, parseValue, scaleFor, type Oklch } from "./colour";

// OKLCH to linear sRGB (Björn Ottosson's matrices), clipped to the gamut as a screen does.
function linear([L, C, h]: Oklch): number[] {
  const a = C * Math.cos((h * Math.PI) / 180);
  const b = C * Math.sin((h * Math.PI) / 180);
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
  const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
  return [
    4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
  ].map((v) => Math.min(1, Math.max(0, v)));
}

function oklab([r, g, b]: number[]): number[] {
  const l = Math.cbrt(0.4122214708 * r! + 0.5363325363 * g! + 0.0514459929 * b!);
  const m = Math.cbrt(0.2119034982 * r! + 0.6806995451 * g! + 0.1073969566 * b!);
  const s = Math.cbrt(0.0883024619 * r! + 0.2817188376 * g! + 0.6299787005 * b!);
  return [0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s];
}

const luminance = ([r, g, b]: number[]) => 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;
const inkLinear = [1, 3, 5].map((i) => {
  const v = parseInt(INK.slice(i, i + 2), 16) / 255;
  return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
});
const contrast = (field: Oklch) => (luminance(linear(field)) + 0.05) / (luminance(inkLinear) + 0.05);

// Machado, Oliveira and Fernandes 2009, severity 1, applied in linear sRGB.
const DEFICIENCY = {
  normal: [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
  protan: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
  deutan: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.01182, 0.04294, 0.968881]],
  tritan: [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.3039]],
};
const seen = (c: Oklch, m: number[][]) => oklab(m.map((row) => row.reduce((sum, k, i) => sum + k * linear(c)[i]!, 0)).map((v) => Math.min(1, Math.max(0, v))));
const distance = (a: number[], b: number[]) => Math.hypot(a[0]! - b[0]!, a[1]! - b[1]!, a[2]! - b[2]!);

/** the opening puzzle's range */
const scale = scaleFor(Array.from({ length: 13 }, (_, i) => i + 2));

describe("field colours", () => {
  it("keep ink text at WCAG AA everywhere", () => {
    for (let v = 2; v <= 14; v += 0.25) expect(contrast(scale(v)), `value ${v}`).toBeGreaterThanOrEqual(4.5);
    for (const [name, c] of Object.entries(FLAT)) expect(contrast(c), name).toBeGreaterThanOrEqual(4.5);
  });
  it("rise in lightness with the value, so order survives without hue", () => {
    for (let v = 3; v <= 14; v++) expect(scale(v)[0]).toBeGreaterThan(scale(v - 1)[0]);
  });
  it("tell the wrong line of the opening puzzle from the others in every kind of colour vision", () => {
    for (const [name, m] of Object.entries(DEFICIENCY)) {
      expect(distance(seen(scale(10), m), seen(scale(6), m)), name).toBeGreaterThan(0.07);
      expect(distance(seen(FLAT.same, m), seen(FLAT.ne, m)), name).toBeGreaterThan(0.1);
    }
  });
  it("are placed by rank, so one huge value does not squeeze the rest together", () => {
    const s = scaleFor([1, 2, 3, 1_000_000]);
    expect(s(2)[0] - s(1)[0]).toBeCloseTo(s(3)[0] - s(2)[0]);
  });
});

describe("values", () => {
  it("reads fractions and interpolates", () => {
    expect(parseValue("-3/4")).toBe(-0.75);
    expect(parseValue("2.5")).toBe(2.5);
    expect(at([2, 4, 8], 1.5)).toBe(6);
  });
});
