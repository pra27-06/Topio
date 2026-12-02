"use client";

import katex from "katex";
import { useMemo } from "react";

interface MathTextProps {
  text: string;
  display?: boolean;
  className?: string;
}

const MATH_TOKEN_RE = /(\$\$[\s\S]+?\$\$|\$[^$\n]+?\$|\\\[[\s\S]+?\\\]|\\\([\s\S]+?\\\))/g;

function renderLatexSegment(raw: string, forceDisplay: boolean): string {
  let expr = raw.trim();
  let isDisplay = forceDisplay;

  if (expr.startsWith("$$") && expr.endsWith("$$")) {
    expr = expr.slice(2, -2).trim();
    isDisplay = true;
  } else if (expr.startsWith("\\[") && expr.endsWith("\\]")) {
    expr = expr.slice(2, -2).trim();
    isDisplay = true;
  } else if (expr.startsWith("$") && expr.endsWith("$")) {
    expr = expr.slice(1, -1).trim();
  } else if (expr.startsWith("\\(") && expr.endsWith("\\)")) {
    expr = expr.slice(2, -2).trim();
  }

  try {
    return katex.renderToString(expr, {
      displayMode: isDisplay,
      throwOnError: false,
      strict: false,
    });
  } catch {
    return expr;
  }
}

export function MathText({ text, display = false, className = "" }: MathTextProps) {
  const parts = useMemo(() => {
    const safe = text || "";
    if (display && !safe.includes("$") && !safe.includes("\\(") && !safe.includes("\\[")) {
      return [{ type: "math" as const, value: safe, display: true }];
    }
    const tokens = safe.split(MATH_TOKEN_RE);
    return tokens
      .filter((t) => t.length > 0)
      .map((t) => {
        const isMath =
          (t.startsWith("$$") && t.endsWith("$$")) ||
          (t.startsWith("$") && t.endsWith("$")) ||
          (t.startsWith("\\[") && t.endsWith("\\]")) ||
          (t.startsWith("\\(") && t.endsWith("\\)"));
        return {
          type: isMath ? ("math" as const) : ("text" as const),
          value: t,
          display: t.startsWith("$$") || t.startsWith("\\["),
        };
      });
  }, [text, display]);

  return (
    <span className={className}>
      {parts.map((part, idx) =>
        part.type === "math" ? (
          <span
            key={idx}
            dangerouslySetInnerHTML={{
              __html: renderLatexSegment(part.value, part.display || display),
            }}
          />
        ) : (
          <span key={idx}>{part.value}</span>
        ),
      )}
    </span>
  );
}
