"use client";

import { Building2, Check, ChevronRight, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";

import {
  getCollegeCatalog,
  type CollegeUniversityInfo,
} from "@/lib/api-client";

export interface CollegeSelectionMeta {
  university: string | null;
  branch: string | null;
  semester: string | null;
  unit_code: string | null;
}

interface CollegeSyllabusSelectorProps {
  setSubject: (s: string) => void;
  setSyllabusTitle: (t: string) => void;
  setSyllabusText: (t: string) => void;
  onMetaChange: (meta: CollegeSelectionMeta) => void;
}

export function CollegeSyllabusSelector({
  setSubject,
  setSyllabusTitle,
  setSyllabusText,
  onMetaChange,
}: CollegeSyllabusSelectorProps) {
  const [universities, setUniversities] = useState<CollegeUniversityInfo[]>([]);
  const [loading, setLoading] = useState(false);
  const [univCode, setUnivCode] = useState<string>("GGSIPU");
  const [branchCode, setBranchCode] = useState<string>("CSE");
  const [semesterNum, setSemesterNum] = useState<number>(3);
  const [subjectCode, setSubjectCode] = useState<string>("");
  const [unitCode, setUnitCode] = useState<string>("");
  const [appliedBanner, setAppliedBanner] = useState<string>("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    void getCollegeCatalog()
      .then((res) => {
        if (!active) return;
        setUniversities(res.universities ?? []);
      })
      .catch(() => {
        // Fallback silently if offline
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const activeUniv =
    universities.find((u) => u.university_code === univCode) ?? universities[0];
  const branches = activeUniv?.branches ?? [];
  const activeBranch =
    branches.find((b) => b.branch_code === branchCode) ?? branches[0];
  const semesters = activeBranch?.semesters ?? [];
  const activeSem =
    semesters.find((s) => s.semester === semesterNum) ?? semesters[0];
  const subjects = activeSem?.subjects ?? [];
  const activeSubject =
    subjects.find((s) => s.subject_code === subjectCode) ?? subjects[0];
  const units = activeSubject?.units ?? [];

  function handleApplyUnit(chosenUnitCode: string) {
    setUnitCode(chosenUnitCode);
    const chosenUnit = units.find((u) => u.unit_code === chosenUnitCode);
    if (!chosenUnit || !activeSubject || !activeUniv || !activeBranch || !activeSem) return;

    const cleanSubj = `${activeSubject.subject_name} (${activeSubject.subject_code})`;
    setSubject(activeSubject.subject_name);
    setSyllabusTitle(`${cleanSubj} — ${chosenUnit.unit_title}`);
    setSyllabusText(chosenUnit.topics);
    onMetaChange({
      university: activeUniv.university_code,
      branch: activeBranch.branch_code,
      semester: String(activeSem.semester),
      unit_code: chosenUnit.unit_code,
    });
    setAppliedBanner(
      `${activeUniv.university_code} · ${activeBranch.branch_code} · Sem ${activeSem.semester} · ${chosenUnit.unit_code}`,
    );
  }

  return (
    <div className="space-y-2 rounded-xl border border-sky-200/90 bg-sky-50/60 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5 text-xs font-extrabold text-slate-900">
          <Building2 className="h-4 w-4 text-sky-600" />
          <span>Delhi University &amp; B.Tech Syllabus Catalog</span>
        </div>
        {loading ? (
          <Loader2 className="h-3.5 w-3.5 animate-spin text-sky-600" />
        ) : (
          appliedBanner && (
            <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-800">
              <Check className="h-3 w-3" />
              {appliedBanner}
            </span>
          )
        )}
      </div>

      {universities.length > 0 && (
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="mb-0.5 block text-[10px] font-bold text-slate-600">
              University
            </label>
            <select
              value={activeUniv?.university_code ?? ""}
              onChange={(e) => {
                setUnivCode(e.target.value);
                setSubjectCode("");
                setUnitCode("");
              }}
              className="w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-[11px] font-semibold text-slate-800 outline-none focus:border-sky-400"
            >
              {universities.map((u) => (
                <option key={u.university_code} value={u.university_code}>
                  {u.university_name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-0.5 block text-[10px] font-bold text-slate-600">Branch</label>
            <select
              value={activeBranch?.branch_code ?? ""}
              onChange={(e) => {
                setBranchCode(e.target.value);
                setSubjectCode("");
                setUnitCode("");
              }}
              className="w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-[11px] font-semibold text-slate-800 outline-none focus:border-sky-400"
            >
              {branches.map((b) => (
                <option key={b.branch_code} value={b.branch_code}>
                  {b.branch_code} · {b.branch_name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-0.5 block text-[10px] font-bold text-slate-600">Semester</label>
            <select
              value={activeSem?.semester ?? 3}
              onChange={(e) => {
                setSemesterNum(Number(e.target.value));
                setSubjectCode("");
                setUnitCode("");
              }}
              className="w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-[11px] font-semibold text-slate-800 outline-none focus:border-sky-400"
            >
              {semesters.map((s) => (
                <option key={s.semester} value={s.semester}>
                  Semester {s.semester}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-0.5 block text-[10px] font-bold text-slate-600">Subject</label>
            <select
              value={activeSubject?.subject_code ?? ""}
              onChange={(e) => {
                setSubjectCode(e.target.value);
                setUnitCode("");
              }}
              className="w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-[11px] font-semibold text-slate-800 outline-none focus:border-sky-400"
            >
              {subjects.map((sub) => (
                <option key={sub.subject_code} value={sub.subject_code}>
                  {sub.subject_code} · {sub.subject_name}
                </option>
              ))}
            </select>
          </div>
        </div>
      )}

      {units.length > 0 && (
        <div className="flex flex-wrap gap-1.5 pt-0.5">
          {units.map((u) => (
            <button
              key={u.unit_code}
              type="button"
              onClick={() => handleApplyUnit(u.unit_code)}
              className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-[10px] font-bold transition ${
                unitCode === u.unit_code
                  ? "border-sky-600 bg-sky-600 text-white shadow-xs"
                  : "border-sky-200 bg-white text-sky-900 hover:bg-sky-100"
              }`}
            >
              <span>{u.unit_code}</span>
              <ChevronRight className="h-3 w-3 opacity-70" />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
