"use client";

import {
  Check,
  Copy,
  Image as ImageIcon,
  Loader2,
  Maximize2,
  MessageCircleQuestion,
  Minimize2,
  RotateCcw,
  Send,
  Sparkles,
  X,
} from "lucide-react";
import { useEffect, useRef, useState, type ChangeEvent, type KeyboardEvent } from "react";

import { MathText } from "@/components/workspace/MathText";
import { useWorkspace } from "@/components/workspace/WorkspaceProvider";
import { askDoubtChat, type DoubtChatMessage } from "@/lib/api-client";

interface ChatBubble extends DoubtChatMessage {
  id: string;
  imagePreviewUrl?: string;
}

interface DoubtChatbotProps {
  open: boolean;
  onClose: () => void;
  onOpen: () => void;
}

function CopyTextButton({ text, label = "Copy" }: { text: string; label?: string }) {
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      // ignore clipboard restrictions
    }
  }

  return (
    <button
      type="button"
      onClick={() => void handleCopy()}
      className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[10px] font-bold text-slate-400 transition hover:bg-slate-200/40 hover:text-slate-700"
    >
      {copied ? <Check className="h-3 w-3 text-emerald-500" /> : <Copy className="h-3 w-3" />}
      <span>{copied ? "Copied" : label}</span>
    </button>
  );
}

/**
 * Renders ChatGPT-grade structured Markdown replies:
 * - Fenced code blocks ```lang ... ``` with language badge + Copy button
 * - Headings (`###` / `##`), numbered & bulleted lists, inline bold/code, and KaTeX math (`$...$` / `$$...$$`)
 */
function RichChatMarkdown({ markdown }: { markdown: string }) {
  const segments = (markdown || "").split(/(```[\s\S]*?```)/g);

  return (
    <div className="space-y-2.5 text-[12.5px] leading-relaxed text-slate-800">
      {segments.map((seg, idx) => {
        if (!seg) return null;
        if (seg.startsWith("```") && seg.endsWith("```")) {
          const inner = seg.slice(3, -3);
          const firstNl = inner.indexOf("\n");
          const lang = firstNl > -1 ? inner.slice(0, firstNl).trim() || "code" : "code";
          const code = (firstNl > -1 ? inner.slice(firstNl + 1) : inner).trim();
          return (
            <div
              key={idx}
              className="overflow-hidden rounded-xl border border-slate-700/70 bg-slate-900 shadow-xs"
            >
              <div className="flex items-center justify-between border-b border-slate-800 bg-slate-950/90 px-3 py-1">
                <span className="font-mono text-[10px] font-bold tracking-wider text-violet-300 uppercase">
                  {lang}
                </span>
                <CopyTextButton text={code} label="Copy code" />
              </div>
              <pre className="overflow-x-auto p-3 font-mono text-[11.5px] leading-relaxed text-slate-100">
                <code>{code}</code>
              </pre>
            </div>
          );
        }

        const lines = seg.split(/\r?\n/);
        return (
          <div key={idx} className="space-y-1.5">
            {lines.map((rawLine, li) => {
              const line = rawLine.trim();
              if (!line) return <div key={li} className="h-1" />;

              if (line.startsWith("### ")) {
                return (
                  <h4 key={li} className="pt-1 text-xs font-extrabold text-violet-900">
                    <MathText text={line.slice(4)} />
                  </h4>
                );
              }
              if (line.startsWith("## ") || line.startsWith("# ")) {
                const heading = line.replace(/^#{1,3}\s+/, "");
                return (
                  <h3 key={li} className="pt-1 text-[13px] font-extrabold text-slate-950">
                    <MathText text={heading} />
                  </h3>
                );
              }
              if (/^[-*•]\s+/.test(line)) {
                return (
                  <div key={li} className="flex items-start gap-2 pl-1">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-violet-500" />
                    <span className="min-w-0 flex-1">
                      <MathText text={line.replace(/^[-*•]\s+/, "")} />
                    </span>
                  </div>
                );
              }
              const numMatch = line.match(/^(\d+\.)\s+(.*)$/);
              if (numMatch) {
                return (
                  <div key={li} className="flex items-start gap-1.5 pl-1">
                    <span className="shrink-0 font-extrabold text-violet-700">{numMatch[1]}</span>
                    <span className="min-w-0 flex-1">
                      <MathText text={numMatch[2]} />
                    </span>
                  </div>
                );
              }
              return (
                <p key={li} className="break-words">
                  <MathText text={line} />
                </p>
              );
            })}
          </div>
        );
      })}
    </div>
  );
}

export function DoubtChatbot({ open, onClose, onOpen }: DoubtChatbotProps) {
  const { mode, language, setLanguage, chatStudyContext } = useWorkspace();

  const [expanded, setExpanded] = useState(false);
  const [useMaterialContext, setUseMaterialContext] = useState(true);
  const [messages, setMessages] = useState<ChatBubble[]>([]);
  const [input, setInput] = useState("");
  const [attachedImage, setAttachedImage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fileRef = useRef<HTMLInputElement | null>(null);
  const scrollEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    scrollEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading, open]);

  async function handleImagePick(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      setError("Please choose a PNG, JPG, or WEBP image.");
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === "string") {
        setAttachedImage(reader.result);
        setError(null);
      }
    };
    reader.readAsDataURL(file);
  }

  async function sendQuestion(customText?: string) {
    const prompt = (customText ?? input).trim();
    if ((!prompt && !attachedImage) || loading) return;

    const effectivePrompt = prompt || "Solve the question shown in this attached image step-by-step.";
    const userBubble: ChatBubble = {
      id: `u_${Date.now()}`,
      role: "user",
      content: effectivePrompt,
      imagePreviewUrl: attachedImage ?? undefined,
    };

    const nextMessages = [...messages, userBubble];
    setMessages(nextMessages);
    if (!customText) setInput("");
    const imageToSend = attachedImage ?? undefined;
    setAttachedImage(null);
    setError(null);
    setLoading(true);

    try {
      const res = await askDoubtChat({
        messages: nextMessages.map((m) => ({ role: m.role, content: m.content })),
        language,
        subject: chatStudyContext?.subject,
        mode,
        study_context:
          useMaterialContext && chatStudyContext?.text ? chatStudyContext.text : undefined,
        image_data_url: imageToSend,
      });

      setMessages((prev) => [
        ...prev,
        {
          id: `a_${Date.now()}`,
          role: "assistant",
          content: res.reply_markdown,
        },
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reach AI Tutor.");
    } finally {
      setLoading(false);
    }
  }

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void sendQuestion();
    }
  }

  const quickStarters = chatStudyContext
    ? [
        `Explain the hardest concept in "${chatStudyContext.title}" from zero`,
        "Give a simple code / formula dry run step-by-step",
        "Ask me 3 important viva / exam questions from this material",
        "What mistakes do students commonly make in this unit?",
      ]
    : [
        "Explain OOPs Polymorphism & Virtual Functions from zero with C++ code",
        "Solve a tough CBSE Class 10 Quadratic / Optics numerical step-by-step",
        "Summarize the key differences & formulas I must memorize for full marks",
        "Check my approach or explain any tricky syllabus topic simply",
      ];

  if (!open) {
    return (
      <button
        type="button"
        onClick={onOpen}
        aria-label="Open Topio AI Doubt Solver"
        className="fixed right-5 bottom-5 z-40 inline-flex items-center gap-2 rounded-full border border-violet-300/80 bg-gradient-to-r from-violet-600 via-indigo-600 to-sky-600 px-4 py-2.5 text-xs font-extrabold text-white shadow-xl transition hover:-translate-y-0.5 hover:brightness-105"
      >
        <MessageCircleQuestion className="h-4 w-4" />
        <span>Ask Doubt AI</span>
        {chatStudyContext && (
          <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-300" />
        )}
      </button>
    );
  }

  return (
    <div
      className={`fixed z-50 flex flex-col overflow-hidden rounded-3xl border border-violet-200/90 bg-white shadow-2xl transition-all ${
        expanded
          ? "inset-4 sm:inset-6 lg:left-auto lg:w-[760px]"
          : "right-3 bottom-3 left-3 h-[78vh] max-h-[680px] sm:left-auto sm:w-[440px]"
      }`}
    >
      {/* Header */}
      <div className="flex items-center justify-between gap-2 border-b border-slate-200 bg-gradient-to-r from-violet-50 via-white to-sky-50 px-4 py-3">
        <div className="flex min-w-0 items-center gap-2.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-violet-200 bg-white shadow-xs">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src="/topio-icon.png" alt="Topio AI" className="h-6 w-6 object-contain" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-1.5">
              <h2 className="truncate text-sm font-extrabold text-slate-950">
                Topio AI Doubt Solver
              </h2>
              <span className="rounded-full bg-emerald-100 px-2 py-0.5 text-[9px] font-extrabold text-emerald-800 uppercase">
                Instant
              </span>
            </div>
            <p className="truncate text-[11px] font-medium text-slate-500">
              {chatStudyContext
                ? `Linked: ${chatStudyContext.title}`
                : "Ask any topic, code, formula, or paper doubt"}
            </p>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-1">
          <button
            type="button"
            onClick={() =>
              setLanguage(language === "Hinglish" ? "Formal English" : "Hinglish")
            }
            title="Switch Tutor Language"
            className="rounded-lg border border-violet-200 bg-white px-2 py-1 text-[10px] font-extrabold text-violet-800 hover:bg-violet-50"
          >
            {language === "Hinglish" ? "Hinglish" : "English"}
          </button>
          {messages.length > 0 && (
            <button
              type="button"
              onClick={() => {
                setMessages([]);
                setError(null);
              }}
              title="New Chat"
              className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>
          )}
          <button
            type="button"
            onClick={() => setExpanded((prev) => !prev)}
            title={expanded ? "Compact view" : "Expand view"}
            className="hidden rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800 sm:inline-flex"
          >
            {expanded ? (
              <Minimize2 className="h-3.5 w-3.5" />
            ) : (
              <Maximize2 className="h-3.5 w-3.5" />
            )}
          </button>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close Doubt Chatbot"
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>

      {/* Active Study Context Toggle Strip */}
      {chatStudyContext && (
        <div className="flex items-center justify-between gap-2 border-b border-violet-100 bg-violet-50/70 px-4 py-1.5 text-[11px]">
          <span className="truncate font-semibold text-violet-900">
            Using uploaded/generated study context
          </span>
          <button
            type="button"
            onClick={() => setUseMaterialContext((v) => !v)}
            className={`shrink-0 rounded-full px-2.5 py-0.5 text-[10px] font-extrabold transition ${
              useMaterialContext
                ? "bg-violet-600 text-white"
                : "border border-slate-300 bg-white text-slate-600"
            }`}
          >
            {useMaterialContext ? "Context ON" : "Context OFF"}
          </button>
        </div>
      )}

      {/* Messages Feed */}
      <div className="flex-1 space-y-3 overflow-y-auto bg-slate-50/60 p-4">
        {messages.length === 0 ? (
          <div className="space-y-4 py-2">
            <div className="rounded-2xl border border-violet-200/80 bg-white p-4 shadow-xs">
              <div className="flex items-center gap-2 text-xs font-extrabold text-violet-900">
                <Sparkles className="h-4 w-4 text-violet-600" />
                <span>Ask Anything — Clear Any Doubt in Seconds</span>
              </div>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                Stuck on a derivation, C++/Python bug, NCERT question, or syllabus concept? Type
                your doubt or upload a question screenshot — get step-by-step answers in{" "}
                <strong>{language === "Hinglish" ? "WhatsApp Hinglish" : "Clear English"}</strong>.
              </p>
            </div>

            <div className="space-y-1.5">
              <div className="font-mono text-[10px] font-bold tracking-wider text-slate-500 uppercase">
                Quick Starters
              </div>
              <div className="grid gap-1.5">
                {quickStarters.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => void sendQuestion(q)}
                    className="rounded-xl border border-slate-200/90 bg-white px-3 py-2 text-left text-xs font-semibold text-slate-700 shadow-2xs transition hover:border-violet-300 hover:bg-violet-50/50 hover:text-violet-950"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex flex-col ${msg.role === "user" ? "items-end" : "items-start"}`}
            >
              <div
                className={`max-w-[92%] rounded-2xl px-3.5 py-2.5 shadow-2xs ${
                  msg.role === "user"
                    ? "bg-slate-900 text-xs font-medium leading-relaxed text-white"
                    : "border border-slate-200/90 bg-white text-slate-900"
                }`}
              >
                {msg.imagePreviewUrl && (
                  /* eslint-disable-next-line @next/next/no-img-element */
                  <img
                    src={msg.imagePreviewUrl}
                    alt="Attached doubt"
                    className="mb-2 max-h-40 rounded-lg border border-white/20 object-contain"
                  />
                )}
                {msg.role === "user" ? (
                  <p className="whitespace-pre-wrap">{msg.content}</p>
                ) : (
                  <div className="space-y-1.5">
                    <RichChatMarkdown markdown={msg.content} />
                    <div className="flex justify-end border-t border-slate-100 pt-1">
                      <CopyTextButton text={msg.content} label="Copy answer" />
                    </div>
                  </div>
                )}
              </div>
            </div>
          ))
        )}

        {loading && (
          <div className="flex items-start">
            <div className="inline-flex items-center gap-2 rounded-2xl border border-violet-200 bg-white px-3.5 py-2.5 text-xs font-bold text-violet-700 shadow-2xs">
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              <span>Solving your doubt...</span>
            </div>
          </div>
        )}

        {error && (
          <p className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-[11px] font-semibold text-rose-700">
            {error}
          </p>
        )}

        <div ref={scrollEndRef} />
      </div>

      {/* Composer */}
      <div className="border-t border-slate-200 bg-white p-3">
        {attachedImage && (
          <div className="mb-2 inline-flex items-center gap-2 rounded-xl border border-violet-200 bg-violet-50/70 p-1.5 pr-2.5">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={attachedImage}
              alt="Question preview"
              className="h-10 w-10 rounded-lg object-cover"
            />
            <span className="text-[11px] font-bold text-violet-900">Image attached</span>
            <button
              type="button"
              onClick={() => setAttachedImage(null)}
              className="rounded-full p-0.5 text-slate-500 hover:bg-white hover:text-rose-600"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        )}

        <div className="flex items-end gap-2">
          <input
            ref={fileRef}
            type="file"
            accept="image/png,image/jpeg,image/webp"
            className="hidden"
            onChange={(e) => void handleImagePick(e)}
          />
          <button
            type="button"
            onClick={() => fileRef.current?.click()}
            title="Attach question photo/screenshot"
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-slate-200 bg-slate-50 text-slate-600 transition hover:border-violet-300 hover:bg-violet-50 hover:text-violet-700"
          >
            <ImageIcon className="h-4 w-4" />
          </button>

          <textarea
            rows={1}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask any doubt about your topic, code, or PDF..."
            className="max-h-28 min-h-[40px] flex-1 resize-none rounded-xl border border-slate-200 bg-slate-50/80 px-3 py-2.5 text-xs font-medium text-slate-900 placeholder:text-slate-400 outline-none focus:border-violet-400 focus:bg-white focus:ring-2 focus:ring-violet-100"
          />

          <button
            type="button"
            disabled={loading || (!input.trim() && !attachedImage)}
            onClick={() => void sendQuestion()}
            aria-label="Send doubt"
            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 text-white shadow-sm transition hover:brightness-105 disabled:opacity-45"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
