"use client";

import { FileCheck2, Loader2, Sparkles } from "lucide-react";

import { useWorkspace } from "@/components/workspace/WorkspaceProvider";
import type { OutputKind } from "@/lib/schemas";

const SCHOOL_SUBJECT_PRESETS = [
  "Science",
  "Mathematics",
  "Physics",
  "Chemistry",
  "Social Science",
];

interface OutputConfigPanelProps {
  classLevel: number;
  setClassLevel: (c: number) => void;
  subject: string;
  setSubject: (s: string) => void;
  totalMarks: number;
  setTotalMarks: (m: number) => void;
  difficulty: "Easy" | "Medium" | "Board-Level";
  setDifficulty: (d: "Easy" | "Medium" | "Board-Level") => void;
  canGenerate: boolean;
  generating: boolean;
  loadingStage: string;
  onGenerate: () => void;
}

export function OutputConfigPanel({
  classLevel,
  setClassLevel,
  subject,
  setSubject,
  totalMarks,
  setTotalMarks,
  difficulty,
  setDifficulty,
  canGenerate,
  generating,
  loadingStage,
  onGenerate,
}: OutputConfigPanelProps) {
  const { mode, studioTrack, outputKind, setOutputKind } = useWorkspace();

  const schoolOutputs: { kind: OutputKind; label: string }[] = [
    { kind: "school_notes", label: "Notes & PPT" },
    { kind: "cheat_sheet", label: "9:16 Cheat Sheet" },
    {
      kind: "cbse_paper",
      label: studioTrack === "teacher" ? "Question Paper (5–100M)" : "CBSE Paper",
    },
  ];

  const collegeOutputs: { kind: OutputKind; label: string }[] = [
    { kind: "college_notes", label: "Notes & PPT" },
    { kind: "cheat_sheet", label: "9:16 Cheat Sheet" },
    { kind: "cbse_paper", label: "Test Paper" },
  ];

  const outputs = mode === "school_cbse" ? schoolOutputs : collegeOutputs;

  return (
    <div className="glass-card space-y-4 p-4">
      <h2 className="text-sm font-bold text-slate-900">2. Configure Output</h2>

      {mode === "school_cbse" && (
        <div>
          <label className="mb-1.5 block text-xs font-bold text-slate-700">CBSE Class</label>
          <div className="grid grid-cols-7 gap-1">
            {[6, 7, 8, 9, 10, 11, 12].map((cls) => (
              <button
                key={cls}
                type="button"
                onClick={() => setClassLevel(cls)}
                className={`rounded-lg py-1.5 text-xs font-bold transition ${
                  classLevel === cls
                    ? "bg-violet-600 text-white shadow-xs"
                    : "bg-white/80 text-slate-700 hover:bg-violet-50"
                }`}
              >
                {cls}
              </button>
            ))}
          </div>
        </div>
      )}

      <div>
        <label className="mb-1.5 block text-xs font-bold text-slate-700">
          {mode === "school_cbse" ? "Subject" : "Subject / Engineering Unit"}
        </label>
        <input
          type="text"
          value={subject}
          onChange={(e) => setSubject(e.target.value)}
          placeholder={
            mode === "school_cbse"
              ? "e.g., Science, Mathematics"
              : "e.g., Digital Electronics, Thermodynamics"
          }
          className="w-full rounded-xl border border-slate-200 bg-white/90 px-3 py-2 text-xs font-medium text-slate-900 outline-none focus:border-violet-400 focus:ring-2 focus:ring-violet-100"
        />
        {mode === "school_cbse" && (
          <div className="mt-2 flex flex-wrap gap-1">
            {SCHOOL_SUBJECT_PRESETS.map((preset) => (
              <button
                key={preset}
                type="button"
                onClick={() => setSubject(preset)}
                className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold transition ${
                  subject === preset
                    ? "bg-violet-100 text-violet-800"
                    : "bg-white/75 text-slate-600 hover:bg-slate-100"
                }`}
              >
                {preset}
              </button>
            ))}
          </div>
        )}
      </div>

      <div>
        <label className="mb-1.5 block text-xs font-bold text-slate-700">Output Format</label>
        <div className="grid grid-cols-2 gap-1.5">
          {outputs.map((opt) => {
            const active = outputKind === opt.kind;
            return (
              <button
                key={opt.kind}
                type="button"
                onClick={() => setOutputKind(opt.kind)}
                className={`rounded-xl border px-3 py-2 text-xs font-bold transition ${
                  active
                    ? opt.kind === "cheat_sheet"
                      ? "border-pink-300 bg-pink-100/90 text-pink-900"
                      : mode === "college_ug"
                        ? "border-sky-300 bg-sky-100/90 text-sky-900"
                        : "border-violet-300 bg-violet-100/90 text-violet-900"
                    : "border-slate-200/80 bg-white/70 text-slate-700 hover:bg-white"
                }`}
              >
                {opt.label}
              </button>
            );
          })}
        </div>
      </div>

      {outputKind === "cbse_paper" && (
        <div
          className={`space-y-3 rounded-xl border p-3 ${
            mode === "college_ug"
              ? "border-sky-200/80 bg-sky-50/50"
              : "border-violet-200/80 bg-violet-50/50"
          }`}
        >
          <div>
            <label
              className={`mb-1 block text-[11px] font-bold ${
                mode === "college_ug" ? "text-sky-900" : "text-violet-900"
              }`}
            >
              {mode === "college_ug" ? "Test Paper Total Marks" : "Test / CBSE Paper Marks"}
            </label>
            <div className="grid grid-cols-4 gap-1">
              {([10, 20, 40, 80] as const).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setTotalMarks(m)}
                  className={`rounded-lg py-1.5 text-[11px] font-bold transition ${
                    totalMarks === m
                      ? mode === "college_ug"
                        ? "bg-sky-600 text-white"
                        : "bg-violet-600 text-white"
                      : "bg-white text-slate-700 hover:bg-slate-100"
                  }`}
                >
                  {m}M
                </button>
              ))}
            </div>
            <div className="mt-2 flex items-center gap-2">
              <label className="text-[11px] font-semibold text-slate-600">Custom Marks:</label>
              <input
                type="number"
                min={5}
                max={100}
                value={totalMarks}
                onChange={(e) => {
                  const val = parseInt(e.target.value, 10);
                  if (!Number.isNaN(val)) {
                    setTotalMarks(Math.min(100, Math.max(5, val)));
                  }
                }}
                className="w-20 rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs font-bold text-slate-900 outline-none focus:border-violet-400"
              />
              <span className="text-[10px] font-medium text-slate-500">5–100 marks</span>
            </div>
          </div>

          <div>
            <label
              className={`mb-1 block text-[11px] font-bold ${
                mode === "college_ug" ? "text-sky-900" : "text-violet-900"
              }`}
            >
              Difficulty Calibration
            </label>
            <div className="grid grid-cols-3 gap-1">
              {(["Easy", "Medium", "Board-Level"] as const).map((d) => (
                <button
                  key={d}
                  type="button"
                  onClick={() => setDifficulty(d)}
                  className={`rounded-lg px-2 py-1.5 text-[11px] font-bold transition ${
                    difficulty === d
                      ? mode === "college_ug"
                        ? "bg-sky-600 text-white"
                        : "bg-violet-600 text-white"
                      : "bg-white text-slate-700 hover:bg-slate-100"
                  }`}
                >
                  {mode === "college_ug" && d === "Board-Level" ? "University" : d}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      <button
        type="button"
        disabled={!canGenerate || generating}
        onClick={onGenerate}
        className={`flex w-full items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-bold text-white shadow-sm transition ${
          !canGenerate || generating
            ? "cursor-not-allowed bg-slate-300"
            : mode === "college_ug"
              ? "bg-sky-600 hover:bg-sky-700"
              : "bg-violet-600 hover:bg-violet-700"
        }`}
      >
        {generating ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>{loadingStage || "Generating..."}</span>
          </>
        ) : (
          <>
            {outputKind === "cbse_paper" ? (
              <FileCheck2 className="h-4 w-4" />
            ) : (
              <Sparkles className="h-4 w-4" />
            )}
            <span>Generate on Try #1</span>
          </>
        )}
      </button>
    </div>
  );
}
