"""Sandboxed C++ / Python verification for generated college notes & numericals.

1. Cleans common LLM header glitches (e.g. ``#include <iostream> included``).
2. Lints C++ ODE step loops against floating-point ``while (x < target)`` drift.
3. Compiles and runs self-contained C++ examples via ``g++`` inside an isolated
   temporary directory with strict safety guards and short timeouts, then
   grounds ``sample_input_output`` and trailing ``dry_run_trace`` values to the
   actual verified stdout.
4. Evaluates pure arithmetic expressions inside ``SolvedNumerical`` steps using a
   safe AST evaluator and corrects arithmetic calculation typos.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
import logging
import math
import operator
import os
import re
import shutil
import subprocess
import tempfile
from typing import Any

logger = logging.getLogger(__name__)

_SAFE_FUNCS = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "exp": math.exp,
    "log": math.log,
    "ln": math.log,
    "log10": math.log10,
    "sqrt": math.sqrt,
    "abs": abs,
    "pow": pow,
    "round": round,
}
_SAFE_CONSTS = {
    "pi": math.pi,
    "e": math.e,
}
_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}
_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_BANNED_CPP_PATTERNS = (
    re.compile(r"#\s*include\s*<\s*(?:fstream|filesystem|unistd\.h|windows\.h|sys/|thread|process\.h|csignal)", re.I),
    re.compile(r"\b(?:system|popen|_popen|exec[lv][pe]?|fork|fopen|freopen|remove|rename)\s*\(", re.I),
)

_INCLUDE_HEADER_RE = re.compile(
    r'^(\s*#\s*include\s*(?:<\s*[^>\n]+\s*>|"[^"\n]+"))(.*)$'
)
_CPP_LANG_RE = re.compile(r"\b(?:c\+\+|cpp|c)\b", re.I)
_PYTHON_LANG_RE = re.compile(r"\b(?:python|py)\b", re.I)

# Detects floating-point ODE stepping like: while (x < xn) or while (t <= t_end)
_FLOAT_WHILE_LOOP_RE = re.compile(
    r"while\s*\(\s*([A-Za-z_]\w*)\s*(<=?|<)\s*([A-Za-z_]\w*|\d+(?:\.\d+)?)\s*\)"
)
_CIN_OR_SCANF_RE = re.compile(r"\b(?:cin\s*>>|scanf\s*\(|getline\s*\()")
_MAIN_FN_RE = re.compile(r"\b(?:int|void)\s+main\s*\(")

_LATEX_FRAC_RE = re.compile(r"\\d?frac\s*\{")
_LATEX_SQRT_RE = re.compile(r"\\sqrt\s*\{")


@dataclass(frozen=True)
class CppExecResult:
    compiled: bool
    executed: bool
    stdout: str = ""
    stderr: str = ""
    skipped_reason: str = ""


def find_gpp_compiler() -> str | None:
    """Locate ``g++`` on PATH or standard Windows MinGW locations."""
    found = shutil.which("g++")
    if found:
        return found
    for candidate in (
        r"C:\MinGW\bin\g++.exe",
        r"C:\msys64\ucrt64\bin\g++.exe",
        r"C:\msys64\mingw64\bin\g++.exe",
        "/usr/bin/g++",
    ):
        if os.path.isfile(candidate):
            return candidate
    return None


def _gpp_env(gpp_path: str) -> dict[str, str]:
    """Ensure compiler DLL directory is on PATH (required for MinGW on Windows)."""
    env = os.environ.copy()
    bin_dir = os.path.dirname(os.path.abspath(gpp_path))
    if bin_dir:
        env["PATH"] = bin_dir + os.pathsep + env.get("PATH", "")
    return env


def is_cpp_code(language: str, code: str) -> bool:
    if _CPP_LANG_RE.search(language or ""):
        return True
    if "#include" in code or "std::" in code or "cout" in code or "printf(" in code:
        return not _PYTHON_LANG_RE.search(language or "")
    return False


def sanitize_cpp_code(code: str) -> str:
    """Clean common LLM C++ mistakes such as trailing junk tokens on #include lines."""
    if not code:
        return code
    cleaned_lines: list[str] = []
    for raw_line in code.replace("\r\n", "\n").splitlines():
        match = _INCLUDE_HEADER_RE.match(raw_line)
        if match:
            directive, trailing = match.group(1), match.group(2).strip()
            # Normalize whitespace inside angle brackets: #include < iostream > -> #include <iostream>
            directive = re.sub(r"<\s*([^>\s]+)\s*>", r"<\1>", directive)
            if trailing.startswith(("//", "/*")):
                cleaned_lines.append(f"{directive} {trailing}")
            else:
                cleaned_lines.append(directive)
        else:
            cleaned_lines.append(raw_line)
    return "\n".join(cleaned_lines)


def _check_safe_cpp(code: str) -> str | None:
    for pat in _BANNED_CPP_PATTERNS:
        if pat.search(code):
            return f"Blocked unsafe C++ API matching {pat.pattern}"
    return None


def lint_cpp_code(code: str, *, topic_context: str = "") -> list[str]:
    """Static lint checks for C++ scientific/numerical code blocks."""
    issues: list[str] = []
    cleaned = sanitize_cpp_code(code)

    # Check ODE/floating-point step loop anti-pattern: while (x < x_target) with x += h
    ctx_lower = f"{topic_context}\n{cleaned}".lower()
    is_ode_or_step = any(
        tok in ctx_lower
        for tok in ("euler", "rk4", "runge", "milne", "adams", "picard", "taylor", "heun", "step size")
    )
    if is_ode_or_step:
        for m in _FLOAT_WHILE_LOOP_RE.finditer(cleaned):
            var_name = m.group(1)
            # Check if var is float/double or incremented by decimal step h inside body
            is_float_var = re.search(
                rf"\b(?:double|float)\b[^;\n]*\b{re.escape(var_name)}\b", cleaned
            )
            has_float_inc = re.search(
                rf"\b{re.escape(var_name)}\s*(?:\+=|=[^;\n]*\+)\s*(?:h|step|\d+\.\d+)",
                cleaned,
            )
            if is_float_var or has_float_inc:
                issues.append(
                    f"Float-accumulation loop 'while ({var_name} {m.group(2)} {m.group(3)})' risks off-by-one IEEE-754 step errors; "
                    "use integer steps: int n = round((x_target - x0) / h); for (int i = 0; i < n; i++)"
                )
                break
    return issues


def check_cpp_syntax(code: str, *, allow_missing_gpp: bool = True) -> tuple[bool, str]:
    """Verify C++ syntax with ``g++ -std=c++14 -fsyntax-only``."""
    cleaned = sanitize_cpp_code(code)
    unsafe = _check_safe_cpp(cleaned)
    if unsafe:
        return False, unsafe

    gpp = find_gpp_compiler()
    if not gpp:
        return (True, "g++ compiler unavailable") if allow_missing_gpp else (False, "g++ compiler not found")

    with tempfile.TemporaryDirectory(prefix="topio_cpp_chk_") as tmpdir:
        src_path = os.path.join(tmpdir, "check.cpp")
        with open(src_path, "w", encoding="utf-8") as f:
            f.write(cleaned)
        try:
            proc = subprocess.run(
                [gpp, "-std=c++14", "-fsyntax-only", src_path],
                cwd=tmpdir,
                env=_gpp_env(gpp),
                capture_output=True,
                text=True,
                timeout=25.0,
            )
        except subprocess.TimeoutExpired:
            logger.warning("g++ syntax check timed out; skipping check.")
            return (
                (True, "g++ syntax check timed out (skipped)")
                if allow_missing_gpp
                else (False, "g++ syntax check timed out")
            )
        except Exception as exc:
            logger.warning("g++ syntax check invocation failed: %s", exc)
            return (
                (True, f"g++ invocation skipped: {exc}")
                if allow_missing_gpp
                else (False, f"g++ invocation failed: {exc}")
            )

        if proc.returncode != 0:
            err_lines = [ln.strip() for ln in proc.stderr.splitlines() if "error:" in ln][:3]
            summary = " | ".join(err_lines) if err_lines else proc.stderr.strip()[:300]
            return False, summary
        return True, ""


def _extract_stdin_from_sample(sample_io: str) -> str:
    """Extract numeric/token sample input from LLM sample_input_output if present."""
    if not sample_io:
        return ""
    m = re.search(
        r"(?is)\binput\s*:?\s*(.+?)(?=\b(?:output|expected|verified|result)\b|$)",
        sample_io,
    )
    if not m:
        return ""
    raw_in = m.group(1).strip()
    tokens = re.findall(r"-?\d+(?:\.\d+)?", raw_in)
    return " ".join(tokens) + ("\n" if tokens else "")


def execute_cpp_program(
    code: str,
    *,
    sample_input_output: str = "",
    compile_timeout: float = 18.0,
    run_timeout: float = 3.0,
) -> CppExecResult:
    """Compile and run a self-contained C++ program in an isolated temp dir."""
    cleaned = sanitize_cpp_code(code)
    unsafe = _check_safe_cpp(cleaned)
    if unsafe:
        return CppExecResult(compiled=False, executed=False, skipped_reason=unsafe)

    if not _MAIN_FN_RE.search(cleaned):
        return CppExecResult(compiled=False, executed=False, skipped_reason="No main() entry point")

    stdin_data = ""
    if _CIN_OR_SCANF_RE.search(cleaned):
        stdin_data = _extract_stdin_from_sample(sample_input_output)
        if not stdin_data:
            ok, syn_err = check_cpp_syntax(cleaned, allow_missing_gpp=True)
            return CppExecResult(
                compiled=ok,
                executed=False,
                stderr=syn_err,
                skipped_reason="Requires interactive stdin with no extractable sample numbers",
            )

    gpp = find_gpp_compiler()
    if not gpp:
        return CppExecResult(compiled=False, executed=False, skipped_reason="g++ unavailable")

    # Avoid triggering Windows Smart App Control popups for unsigned temporary .exe files on dev PCs.
    # Linux (Render Docker container) compiles and executes sandbox binaries directly.
    if os.name == "nt" and os.environ.get("TOPIO_RUN_WINDOWS_CPP_EXE") != "1":
        ok, syn_err = check_cpp_syntax(cleaned, allow_missing_gpp=True)
        return CppExecResult(
            compiled=ok,
            executed=False,
            stderr=syn_err,
            skipped_reason="Windows safe mode: syntax-checked without running unsigned .exe locally",
        )

    exe_name = "prog.exe" if os.name == "nt" else "prog"
    with tempfile.TemporaryDirectory(prefix="topio_cpp_run_") as tmpdir:
        src_path = os.path.join(tmpdir, "main.cpp")
        exe_path = os.path.join(tmpdir, exe_name)
        with open(src_path, "w", encoding="utf-8") as f:
            f.write(cleaned)

        try:
            comp = subprocess.run(
                [gpp, "-O0", "-std=c++14", src_path, "-o", exe_path],
                cwd=tmpdir,
                env=_gpp_env(gpp),
                capture_output=True,
                text=True,
                timeout=compile_timeout,
            )
        except Exception as exc:
            return CppExecResult(compiled=False, executed=False, stderr=str(exc))

        if comp.returncode != 0:
            return CppExecResult(compiled=False, executed=False, stderr=comp.stderr.strip()[:500])

        try:
            run_proc = subprocess.run(
                [exe_path],
                cwd=tmpdir,
                env=_gpp_env(gpp),
                input=stdin_data,
                capture_output=True,
                text=True,
                timeout=run_timeout,
            )
        except subprocess.TimeoutExpired:
            return CppExecResult(compiled=True, executed=False, stderr="Execution timed out")
        except OSError as exc:
            # Windows Smart App Control (WinError 4551) may block running unsigned temp .exe locally;
            # Linux Render Docker container executes compiled binaries without restriction.
            return CppExecResult(
                compiled=True,
                executed=False,
                stderr=str(exc),
                skipped_reason="OS execution policy blocked temporary binary",
            )
        except Exception as exc:
            return CppExecResult(compiled=True, executed=False, stderr=str(exc))

        if run_proc.returncode != 0:
            return CppExecResult(
                compiled=True,
                executed=False,
                stdout=run_proc.stdout.strip()[:1200],
                stderr=run_proc.stderr.strip()[:400],
            )

        out = run_proc.stdout.strip()
        if len(out) > 1200:
            out = out[:1200].rstrip() + "\n..."
        return CppExecResult(compiled=True, executed=True, stdout=out)


def _sync_dry_run_with_stdout(dry_run_trace: str, stdout: str) -> str:
    """Ground hallucinated trailing dry-run numbers to verified g++ execution output."""
    if not stdout.strip():
        return dry_run_trace
    out_lines = [ln.strip() for ln in stdout.splitlines() if ln.strip()]
    compact_summary = " | ".join(out_lines[-3:])
    out_nums = re.findall(r"-?\d+(?:\.\d+)?", out_lines[-1])
    trace = (dry_run_trace or "").strip()
    if "[Verified Executed Output]:" in trace:
        return trace

    # If the final scalar assignment in dry_run_trace disagrees with the final scalar printed by C++, fix it cleanly
    if out_nums and len(out_nums) == 1:
        actual_val = float(out_nums[0])
        actual_str = out_nums[0]
        last_num_match = None
        for m in re.finditer(r"(-?\d+(?:\.\d+)?)", trace):
            last_num_match = m
        if last_num_match:
            try:
                claimed_val = float(last_num_match.group(1))
                if abs(claimed_val - actual_val) > max(1e-3, abs(actual_val) * 0.002):
                    start, end = last_num_match.span(1)
                    trace = trace[:start] + actual_str + trace[end:]
            except ValueError:
                pass

    return f"{trace}\n[Verified Executed Output]: {compact_summary}".strip()


def _extract_braced(text: str, open_brace_idx: int) -> tuple[str, int] | None:
    """Given index of '{', return (inner_text, index_after_closing_brace) or None."""
    if open_brace_idx >= len(text) or text[open_brace_idx] != "{":
        return None
    depth = 0
    for i in range(open_brace_idx, len(text)):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[open_brace_idx + 1 : i], i + 1
    return None


def _latex_to_python_expr(raw: str) -> str:
    """Convert a pure numeric LaTeX expression into a Python math expression string."""
    s = raw.strip()
    # Strip math delimiters & LaTeX formatting
    s = s.replace("$$", "").replace("$", "")
    s = re.sub(r"\\text\s*\{[^}]*\}", " ", s)
    s = re.sub(r"\\(?:left|right|quad|qquad|,|;|!)", "", s)
    s = s.replace("\\times", "*").replace("\\cdot", "*").replace("\\div", "/")
    s = s.replace("×", "*").replace("÷", "/").replace("−", "-")

    # Expand \frac{a}{b} and \sqrt{a} iteratively to handle nesting cleanly
    for _ in range(8):
        m_frac = _LATEX_FRAC_RE.search(s)
        if m_frac:
            num = _extract_braced(s, m_frac.end() - 1)
            if num:
                num_inner, idx = num
                while idx < len(s) and s[idx].isspace():
                    idx += 1
                den = _extract_braced(s, idx) if idx < len(s) and s[idx] == "{" else None
                if den:
                    den_inner, end_idx = den
                    s = s[: m_frac.start()] + f"(({num_inner})/({den_inner}))" + s[end_idx:]
                    continue
        m_sqrt = _LATEX_SQRT_RE.search(s)
        if m_sqrt:
            arg = _extract_braced(s, m_sqrt.end() - 1)
            if arg:
                inner, end_idx = arg
                s = s[: m_sqrt.start()] + f"sqrt({inner})" + s[end_idx:]
                continue
        break

    s = s.replace("^", "**")
    s = s.replace("{", "(").replace("}", ")")
    # Insert explicit multiplication: 2( -> 2*(, )( -> )*(, 2sqrt( -> 2*sqrt(
    s = re.sub(r"(\d|\))\s*\(", r"\1*(", s)
    s = re.sub(r"\)\s*(\d|[A-Za-z_])", r")*\1", s)
    s = re.sub(r"(\d)\s*(sqrt|sin|cos|tan|exp|log|ln|log10|pi)\b", r"\1*\2", s)
    return s.strip()


def _eval_ast(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_ast(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.Name):
        if node.id in _SAFE_CONSTS:
            return _SAFE_CONSTS[node.id]
        raise ValueError(f"Unknown symbol {node.id}")
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return float(_UNARY_OPS[type(node.op)](_eval_ast(node.operand)))
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        right = _eval_ast(node.right)
        left = _eval_ast(node.left)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("Exponent too large")
        return float(_BIN_OPS[type(node.op)](left, right))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS:
        if node.keywords or len(node.args) > 2:
            raise ValueError("Invalid call signature")
        fn = _SAFE_FUNCS[node.func.id]
        args = [_eval_ast(a) for a in node.args]
        return float(fn(*args))
    raise ValueError(f"Disallowed AST node: {type(node).__name__}")


def evaluate_arithmetic_expression(expr: str) -> float | None:
    """Safely evaluate a pure LaTeX or plain-math arithmetic expression, or None."""
    try:
        py_expr = _latex_to_python_expr(expr)
        if not py_expr or len(py_expr) > 280:
            return None
        tree = ast.parse(py_expr, mode="eval")
        val = _eval_ast(tree)
        if not math.isfinite(val):
            return None
        return val
    except Exception:
        return None


def _format_corrected_number(actual: float, claimed_str: str) -> str:
    if "." in claimed_str:
        decimals = len(claimed_str.split(".", 1)[1])
        decimals = max(2, min(6, decimals))
        return f"{actual:.{decimals}f}"
    if abs(actual - round(actual)) < 1e-6:
        return str(int(round(actual)))
    return f"{actual:.5f}".rstrip("0").rstrip(".")


def verify_and_fix_arithmetic_in_text(text: str) -> tuple[str, list[tuple[str, str]]]:
    """Check chained '=' segments where LHS is pure arithmetic and RHS is a decimal/int literal.

    Returns (fixed_text, list_of_(old_number, new_number)_corrections).
    """
    if "=" not in text:
        return text, []

    corrections: list[tuple[str, str]] = []
    # Process line-by-line or $$...$$ chunks cleanly
    parts = text.split("=")
    if len(parts) < 2:
        return text, []

    updated_parts = list(parts)
    for idx in range(len(updated_parts) - 1):
        lhs_raw = updated_parts[idx].strip()
        rhs_raw = updated_parts[idx + 1].strip()
        # Clean leading/trailing $ or delimiters just for numeric match on RHS
        m_rhs = re.match(r"^[\$]*\s*(-?\d+(?:\.\d+)?)\b(.*)$", rhs_raw, re.DOTALL)
        if not m_rhs:
            continue
        # Ensure RHS isn't just the numerator of something else like '1/6(...)' or '(...)+...'
        after_rhs = m_rhs.group(2).lstrip()
        if after_rhs and after_rhs[0] in ("+", "-", "*", "/", "^", "(", "\\"):
            if not after_rhs.startswith(("\\text", "\\,", "\\)", "$$", "$")):
                continue

        # Trim trailing '$' on LHS if split fell across inline math
        lhs_eval = evaluate_arithmetic_expression(lhs_raw)
        if lhs_eval is None:
            continue
        claimed_str = m_rhs.group(1)
        try:
            claimed_val = float(claimed_str)
        except ValueError:
            continue

        tol = max(1e-4, abs(lhs_eval) * 1e-4)
        if abs(lhs_eval - claimed_val) > tol:
            fixed_str = _format_corrected_number(lhs_eval, claimed_str)
            if fixed_str != claimed_str:
                # Preserve exact whitespace/math prefix before claimed_str in updated_parts[idx + 1]
                updated_parts[idx + 1] = re.sub(
                    rf"(-?){re.escape(claimed_str.lstrip('-'))}\b",
                    fixed_str,
                    updated_parts[idx + 1],
                    count=1,
                )
                corrections.append((claimed_str, fixed_str))

    return "=".join(updated_parts), corrections


def verify_and_fix_college_document(doc: Any) -> Any:
    """Mutate a CollegeNotesDocument in-place to ground C++ I/O & numerical arithmetic."""
    topics = getattr(doc, "topics", None)
    if not isinstance(topics, list):
        return doc

    for topic in topics:
        topic_ctx = getattr(topic, "topic_title", "")
        # 1. Ground C++ examples via real g++ compilation & execution
        for ex in getattr(topic, "code_examples", []) or []:
            if not is_cpp_code(getattr(ex, "language", ""), getattr(ex, "code", "")):
                continue
            ex.code = sanitize_cpp_code(ex.code)
            exec_res = execute_cpp_program(
                ex.code,
                sample_input_output=getattr(ex, "sample_input_output", ""),
            )
            if exec_res.executed and exec_res.stdout:
                stdin_used = _extract_stdin_from_sample(getattr(ex, "sample_input_output", ""))
                if stdin_used:
                    ex.sample_input_output = (
                        f"Input: {stdin_used.strip()}\n"
                        f"Verified Output (g++ executed):\n{exec_res.stdout}"
                    )
                else:
                    ex.sample_input_output = f"Verified Output (g++ executed):\n{exec_res.stdout}"
                ex.dry_run_trace = _sync_dry_run_with_stdout(
                    getattr(ex, "dry_run_trace", ""),
                    exec_res.stdout,
                )
            elif exec_res.compiled is False and exec_res.stderr:
                logger.warning(
                    "C++ verification compile failure in '%s' (%s): %s",
                    ex.code_id,
                    topic_ctx,
                    exec_res.stderr,
                )

        # 2. Verify & fix pure arithmetic calculations in solved_numericals
        for num in getattr(topic, "solved_numericals", []) or []:
            last_replacements: list[tuple[str, str]] = []
            for step in getattr(num, "solution_steps", []) or []:
                fixed_calc, replacements = verify_and_fix_arithmetic_in_text(step.calculation_latex)
                if replacements:
                    step.calculation_latex = fixed_calc
                    last_replacements.extend(replacements)
                    for old_v, new_v in replacements:
                        if old_v in (step.intermediate_result or ""):
                            step.intermediate_result = step.intermediate_result.replace(old_v, new_v)
            if last_replacements and getattr(num, "final_answer_latex", None):
                for old_v, new_v in last_replacements:
                    if old_v in num.final_answer_latex:
                        num.final_answer_latex = num.final_answer_latex.replace(old_v, new_v)

    return doc
