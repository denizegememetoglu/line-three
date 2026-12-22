import { useEffect, useMemo, useState } from "react";

type Katex = typeof import("katex").default;

// KaTeX is only needed once the engine produces LaTeX, so it is loaded lazily and kept out of the first-paint bundle.
let katexPromise: Promise<Katex> | null = null;
let katexLoaded: Katex | null = null;
function loadKatex(): Promise<Katex> {
  katexPromise ??= import("katex").then((m) => (katexLoaded = m.default));
  return katexPromise;
}

interface Props {
  latex: string;
  /** plain-text reading for assistive tech */
  plain: string;
  display?: boolean;
  className?: string;
}

export function MathView({ latex, plain, display = false, className }: Props) {
  const [katex, setKatex] = useState<Katex | null>(katexLoaded);
  useEffect(() => {
    if (!katex) void loadKatex().then(setKatex);
  }, [katex]);
  const html = useMemo(
    () => (katex ? katex.renderToString(latex, { throwOnError: false, displayMode: display, output: "html", strict: "ignore" }) : null),
    [katex, latex, display],
  );
  if (html === null) return <span role="img" aria-label={plain} className={className}>{plain}</span>;
  return <span role="img" aria-label={plain} className={className} dangerouslySetInnerHTML={{ __html: html }} />;
}
