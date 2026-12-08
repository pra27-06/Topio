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

const INLINE_MD_RE = /(\*\*[^*\n]+?\*\*|`[^`\n]+?`)/g;

function renderRichPlainText(text: string, keyPrefix: number) {
  const chunks = text.split(INLINE_MD_RE);
  if (chunks.length === 1) return <span key={keyPrefix}>{text}</span>;
  return (
    <span key={keyPrefix}>
      {chunks.map((chunk, i) => {
        if (!chunk) return null;
        if (chunk.startsWith("**") && chunk.endsWith("**") && chunk.length > 4) {
          return (
            <strong key={i} className="font-bold text-slate-900">
              {chunk.slice(2, -2)}
            </strong>
          );
        }
        if (chunk.startsWith("`") && chunk.endsWith("`") && chunk.length > 2) {
          return (
            <code
              key={i}
              className="rounded bg-slate-100 px-1 py-0.5 font-mono text-[0.88em] text-slate-900"
            >
              {chunk.slice(1, -1)}
            </code>
          );
        }
        return <span key={i}>{chunk}</span>;
      })}
    </span>
  );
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
          value: isMath ? t : t.replace(/\\r\\n|\\n/g, "\n"),
          display: t.startsWith("$$") || t.startsWith("\\["),
        };
      });
  }, [text, display]);

  return (
    <span className={`whitespace-pre-line ${className}`}>
      {parts.map((part, idx) =>
        part.type === "math" ? (
          <span
            key={idx}
            dangerouslySetInnerHTML={{
              __html: renderLatexSegment(part.value, part.display || display),
            }}
          />
        ) : (
          renderRichPlainText(part.value, idx)
        ),
      )}
    </span>
  );
}
