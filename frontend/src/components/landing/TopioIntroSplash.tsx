"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Volume2, VolumeX } from "lucide-react";

interface TopioIntroSplashProps {
  onComplete: () => void;
}

/**
 * Pure Web Audio synthesizer for:
 * 1) Last portion of the thin pencil glide (airy shimmer + crystal ping)
 * 2) Magical celesta / harp completion arpeggio when "Topio" finishes
 */
function createAudioEngine() {
  const AudioCtx =
    typeof window !== "undefined"
      ? window.AudioContext ||
        (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
      : undefined;
  if (!AudioCtx) return null;
  try {
    return new AudioCtx();
  } catch {
    return null;
  }
}

function playPencilFinishSound(ctx: AudioContext | null) {
  if (!ctx || ctx.state !== "running") return;
  const now = ctx.currentTime;

  // Soft filtered noise whisper mimicking a fine pencil tip finishing the line
  const bufferSize = Math.floor(ctx.sampleRate * 0.24);
  const noiseBuffer = ctx.createBuffer(1, bufferSize, ctx.sampleRate);
  const output = noiseBuffer.getChannelData(0);
  for (let i = 0; i < bufferSize; i++) {
    output[i] = (Math.random() * 2 - 1) * Math.exp(-i / (bufferSize * 0.45));
  }
  const whiteNoise = ctx.createBufferSource();
  whiteNoise.buffer = noiseBuffer;

  const filter = ctx.createBiquadFilter();
  filter.type = "bandpass";
  filter.frequency.setValueAtTime(2400, now);
  filter.frequency.exponentialRampToValueAtTime(4200, now + 0.22);
  filter.Q.value = 3.2;

  const noiseGain = ctx.createGain();
  noiseGain.gain.setValueAtTime(0.001, now);
  noiseGain.gain.linearRampToValueAtTime(0.09, now + 0.04);
  noiseGain.gain.exponentialRampToValueAtTime(0.001, now + 0.24);

  whiteNoise.connect(filter);
  filter.connect(noiseGain);
  noiseGain.connect(ctx.destination);
  whiteNoise.start(now);

  // Delicate bright crystal ping as pencil reaches final "o"
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.type = "sine";
  osc.frequency.setValueAtTime(1174.66, now + 0.1); // D6
  osc.frequency.exponentialRampToValueAtTime(1318.51, now + 0.28); // E6
  gain.gain.setValueAtTime(0.0001, now + 0.1);
  gain.gain.linearRampToValueAtTime(0.14, now + 0.13);
  gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.48);
  osc.connect(gain);
  gain.connect(ctx.destination);
  osc.start(now + 0.1);
  osc.stop(now + 0.5);
}

function playMagicalCompletionSound(ctx: AudioContext | null) {
  if (!ctx || ctx.state !== "running") return;
  const now = ctx.currentTime;
  // Warm celesta arpeggio: C5 -> E5 -> G5 -> B5 -> E6
  const notes = [523.25, 659.25, 783.99, 987.77, 1318.51];
  notes.forEach((freq, idx) => {
    const start = now + idx * 0.068;
    const osc = ctx.createOscillator();
    const over = ctx.createOscillator();
    const gain = ctx.createGain();

    osc.type = "triangle";
    osc.frequency.setValueAtTime(freq, start);

    over.type = "sine";
    over.frequency.setValueAtTime(freq * 2, start);

    const overGain = ctx.createGain();
    overGain.gain.setValueAtTime(0.28, start);

    gain.gain.setValueAtTime(0.0001, start);
    gain.gain.linearRampToValueAtTime(0.17, start + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, start + 0.78);

    osc.connect(gain);
    over.connect(overGain);
    overGain.connect(gain);
    gain.connect(ctx.destination);

    osc.start(start);
    over.start(start);
    osc.stop(start + 0.75);
    over.stop(start + 0.75);
  });
}

function clamp01(v: number) {
  return Math.max(0, Math.min(1, v));
}

function easeOutCubic(x: number) {
  return 1 - Math.pow(1 - x, 3);
}

function easeOutBack(x: number) {
  const c1 = 1.70158;
  const c3 = c1 + 1;
  return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
}

export function TopioIntroSplash({ onComplete }: TopioIntroSplashProps) {
  const [elapsedMs, setElapsedMs] = useState(0);
  const [fadingOut, setFadingOut] = useState(false);
  const [soundEnabled, setSoundEnabled] = useState(true);
  const [audioUnlocked, setAudioUnlocked] = useState(false);

  const audioCtxRef = useRef<AudioContext | null>(null);
  const pencilSoundPlayedRef = useRef(false);
  const magicSoundPlayedRef = useRef(false);
  const missedPencilRef = useRef(false);
  const missedMagicRef = useRef(false);
  const soundEnabledRef = useRef(true);
  const completedRef = useRef(false);
  const onCompleteRef = useRef(onComplete);

  soundEnabledRef.current = soundEnabled;
  onCompleteRef.current = onComplete;

  const flushPendingSounds = useCallback((ctx: AudioContext | null) => {
    if (!ctx || ctx.state !== "running" || !soundEnabledRef.current) return;
    if (missedMagicRef.current && !magicSoundPlayedRef.current) {
      missedMagicRef.current = false;
      magicSoundPlayedRef.current = true;
      missedPencilRef.current = false;
      pencilSoundPlayedRef.current = true;
      playMagicalCompletionSound(ctx);
      return;
    }
    if (missedPencilRef.current && !pencilSoundPlayedRef.current) {
      missedPencilRef.current = false;
      pencilSoundPlayedRef.current = true;
      playPencilFinishSound(ctx);
    }
  }, []);

  const unlockAudio = useCallback(() => {
    if (!audioCtxRef.current) {
      audioCtxRef.current = createAudioEngine();
    }
    const ctx = audioCtxRef.current;
    if (!ctx) return;
    if (ctx.state === "suspended") {
      ctx
        .resume()
        .then(() => {
          const running = ctx.state === "running";
          setAudioUnlocked(running);
          if (running) flushPendingSounds(ctx);
        })
        .catch(() => {});
    } else if (ctx.state === "running") {
      setAudioUnlocked(true);
      flushPendingSounds(ctx);
    }
  }, [flushPendingSounds]);

  useEffect(() => {
    unlockAudio();
    const handleUnlock = () => unlockAudio();
    window.addEventListener("pointerdown", handleUnlock, { passive: true });
    window.addEventListener("touchstart", handleUnlock, { passive: true });
    window.addEventListener("keydown", handleUnlock, { passive: true });
    return () => {
      window.removeEventListener("pointerdown", handleUnlock);
      window.removeEventListener("touchstart", handleUnlock);
      window.removeEventListener("keydown", handleUnlock);
    };
  }, [unlockAudio]);

  const finishIntro = useCallback(() => {
    if (completedRef.current) return;
    completedRef.current = true;
    setFadingOut(true);
    window.setTimeout(() => {
      onCompleteRef.current();
    }, 450);
  }, []);

  useEffect(() => {
    let cancelled = false;
    let rafId = 0;

    // Wait briefly for the 3 intro logo PNGs to decode over CDN before ticking 3.75s,
    // so the intro animation never finishes invisibly while assets are still downloading.
    const preloadSources = ["/topio-hat-wings.png", "/topio-t-stem.png", "/topio-opio-word.png"];
    const waitForAsset = (src: string) =>
      new Promise<void>((resolve) => {
        const img = new window.Image();
        img.onload = () => resolve();
        img.onerror = () => resolve();
        img.src = src;
        if (img.complete) resolve();
      });

    const timeoutGuard = new Promise<void>((resolve) => {
      window.setTimeout(resolve, 1200);
    });

    void Promise.race([Promise.all(preloadSources.map(waitForAsset)), timeoutGuard]).then(() => {
      if (cancelled) return;
      const start = performance.now();
      const totalMs = 3850;

      const tick = (now: number) => {
        const ms = now - start;
        setElapsedMs(ms);

        // Sound 1: Last portion of the thin pencil glide (~2120ms)
        if (ms >= 2120 && !pencilSoundPlayedRef.current && !missedPencilRef.current) {
          if (soundEnabledRef.current) {
            if (audioCtxRef.current?.state === "running") {
              pencilSoundPlayedRef.current = true;
              playPencilFinishSound(audioCtxRef.current);
            } else {
              missedPencilRef.current = true;
            }
          }
        }

        // Sound 2: Magical chord right as "Topio" + little boy complete (~2450ms)
        if (ms >= 2450 && !magicSoundPlayedRef.current && !missedMagicRef.current) {
          if (soundEnabledRef.current) {
            if (audioCtxRef.current?.state === "running") {
              magicSoundPlayedRef.current = true;
              playMagicalCompletionSound(audioCtxRef.current);
            } else {
              missedMagicRef.current = true;
            }
          }
        }

        if (ms < totalMs) {
          rafId = window.requestAnimationFrame(tick);
        } else {
          finishIntro();
        }
      };

      rafId = window.requestAnimationFrame(tick);
    });

    return () => {
      cancelled = true;
      window.cancelAnimationFrame(rafId);
    };
  }, [finishIntro]);

  useEffect(() => {
    return () => {
      if (audioCtxRef.current && audioCtxRef.current.state !== "closed") {
        audioCtxRef.current.close().catch(() => {});
      }
    };
  }, []);

  // Choreography progress values
  // Beat 1 (0..750ms): Magical Education Hat Crest settles on top of T
  const hatP = easeOutCubic(clamp01(elapsedMs / 680));
  const badgeFadeOut = clamp01((elapsedMs - 780) / 380);

  // Beat 2 (650..1250ms): Drop T's lower sky-blue stem down from under the wings
  const stemP = easeOutBack(clamp01((elapsedMs - 650) / 560));
  const stemTranslateY = (1 - stemP) * -28; // percentage upward tucked behind wings

  // Beat 3 (1160..2360ms): Smooth left-to-right "opio" reveal + light pencil underline
  const opioP = easeOutCubic(clamp01((elapsedMs - 1160) / 1120));
  // In the 860x656 artboard, opio starts at x=398 (46.2%) and ends at x=846 (98.4%)
  const opioClipRightPct = 100 - (45.5 + opioP * 54.5);

  // Light underline draws left-to-right starting slightly left under T -> past last 'o'
  // Range inside expanded viewBox (width 980, height 720; logo occupies 0..860 x 0..656):
  // Underline starts at x=280 (T stem bottom-left/center edge) -> x=846 (last 'o' right edge)
  const lineStart = 285;
  const lineEnd = 842;
  const lineY = 648;
  const lineLen = lineEnd - lineStart;
  const pencilDrawP = easeOutCubic(clamp01((elapsedMs - 1220) / 1140));
  const tipX = lineStart + pencilDrawP * lineLen;
  const pencilVisible = elapsedMs >= 1180 && elapsedMs <= 2780;
  const pencilLift = clamp01((elapsedMs - 2420) / 360);

  // Beat 4 (2360..3100ms): Cute little student boy hops down on the last 'o' side
  const boyRaw = clamp01((elapsedMs - 2360) / 560);
  const boyBounce = boyRaw > 0 ? easeOutBack(boyRaw) : 0;
  const boyYOffset = (1 - boyBounce) * -70;

  return (
    <div
      onClick={unlockAudio}
      className={`fixed inset-0 z-50 flex flex-col items-center justify-center overflow-hidden bg-gradient-to-br from-[#F7F6FF] via-[#F2F4FF] to-[#FFF2F9] px-4 transition-all duration-500 ${
        fadingOut ? "pointer-events-none scale-105 opacity-0" : "opacity-100"
      }`}
    >
      {/* Soft Pastel Ambient Aura Behind Logo */}
      <div
        className="pointer-events-none absolute h-[440px] w-[440px] rounded-full blur-3xl transition-transform duration-700"
        style={{
          background:
            "radial-gradient(circle, rgba(167,139,250,0.22) 0%, rgba(56,189,248,0.16) 45%, rgba(244,114,182,0.12) 80%, transparent 100%)",
          transform: `scale(${0.75 + hatP * 0.35})`,
        }}
      />

      {/* Top Controls: Sound Toggle + Skip */}
      <div className="absolute top-5 right-5 z-30 flex items-center gap-2">
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            if (!audioCtxRef.current) {
              audioCtxRef.current = createAudioEngine();
            }
            const ctx = audioCtxRef.current;
            if (ctx && ctx.state === "suspended") {
              void ctx.resume().then(() => {
                setAudioUnlocked(ctx.state === "running");
                if (soundEnabled && !magicSoundPlayedRef.current) {
                  magicSoundPlayedRef.current = true;
                  playMagicalCompletionSound(ctx);
                }
              });
            }
            if (!audioUnlocked && soundEnabled) {
              setSoundEnabled(true);
              if (ctx && ctx.state === "running" && !magicSoundPlayedRef.current) {
                magicSoundPlayedRef.current = true;
                playMagicalCompletionSound(ctx);
              }
            } else {
              setSoundEnabled((prev) => !prev);
            }
          }}
          className="inline-flex items-center gap-1.5 rounded-full border border-violet-200/80 bg-white/90 px-3 py-1.5 text-xs font-bold text-slate-700 shadow-xs backdrop-blur-md transition hover:bg-white"
        >
          {soundEnabled ? (
            <Volume2 className="h-3.5 w-3.5 text-violet-600" />
          ) : (
            <VolumeX className="h-3.5 w-3.5 text-slate-400" />
          )}
          <span>{soundEnabled ? (audioUnlocked ? "Sound On" : "Tap for Sound") : "Muted"}</span>
        </button>

        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            finishIntro();
          }}
          className="rounded-full border border-slate-200 bg-white/85 px-3.5 py-1.5 text-xs font-bold text-slate-700 shadow-xs backdrop-blur-md transition hover:bg-white hover:text-violet-700"
        >
          Skip Intro →
        </button>
      </div>

      {/* Central Choreography Stage */}
      <div className="relative flex w-full max-w-[540px] flex-col items-center">
        {/* Stage aspect ratio matches 980 x 720 expanded viewBox */}
        <div
          className="relative w-[min(92vw,540px)]"
          style={{ aspectRatio: "980 / 720" }}
        >
          {/* Beat 1: Magical Education Hat Sign floating atop T crest before wings settle */}
          <div
            className="pointer-events-none absolute top-[-2%] left-[21%] z-30 w-[26%] transition-opacity"
            style={{
              opacity: clamp01(hatP) * (1 - badgeFadeOut * 0.92),
              transform: `translateY(${(1 - hatP) * -26}px) scale(${0.7 + hatP * 0.34}) rotate(${
                (1 - hatP) * -10
              }deg)`,
            }}
          >
            <svg viewBox="0 0 180 110" className="h-full w-full overflow-visible">
              <defs>
                <linearGradient id="topioCapGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                  <stop offset="0%" stopColor="#8B5CF6" />
                  <stop offset="55%" stopColor="#EC4899" />
                  <stop offset="100%" stopColor="#38BDF8" />
                </linearGradient>
              </defs>
              {/* Soft magical halo behind graduation cap */}
              <ellipse cx="90" cy="56" rx="58" ry="26" fill="url(#topioCapGrad)" opacity="0.18" />
              {/* Cap Mortarboard Top */}
              <path
                d="M90 16 L156 44 L90 70 L24 44 Z"
                fill="url(#topioCapGrad)"
                stroke="#FFFFFF"
                strokeWidth="2.5"
                strokeLinejoin="round"
              />
              {/* Cap Crown */}
              <path
                d="M52 57 L52 79 C52 87 69 94 90 94 C111 94 128 87 128 79 L128 57 L90 72 Z"
                fill="#7C3AED"
                opacity="0.88"
              />
              {/* Tassel */}
              <path
                d="M90 44 L138 56 L138 82"
                fill="none"
                stroke="#F59E0B"
                strokeWidth="3"
                strokeLinecap="round"
              />
              <circle cx="138" cy="85" r="5" fill="#FBBF24" />
              {/* Soft circular magic motes (zero 4-point cross stars) */}
              <circle cx="28" cy="24" r="3.5" fill="#A78BFA" />
              <circle cx="155" cy="24" r="3" fill="#38BDF8" />
              <circle cx="144" cy="14" r="2.2" fill="#F472B6" />
            </svg>
          </div>

          {/* Logo Artboard (occupies exact 860x656 top-left aligned inside 980x720) */}
          <div
            className="absolute top-0 left-0"
            style={{ width: `${(860 / 980) * 100}%`, height: `${(656 / 720) * 100}%` }}
          >
            {/* Beat 2: Lower Sky-Blue Stem dropping cleanly from under the V-crease */}
            <div
              className="pointer-events-none absolute inset-0 z-10"
              style={{
                clipPath: "polygon(28% 41%, 38% 39%, 49% 41%, 49% 100%, 28% 100%)",
              }}
            >
              <img
                src="/topio-t-stem.png"
                alt=""
                className="h-full w-full object-contain"
                style={{
                  opacity: elapsedMs >= 640 ? 1 : 0,
                  transform: `translateY(${stemTranslateY}%)`,
                }}
              />
            </div>

            {/* Beat 1b: Folded Education-Hat Chevron Wings ("T" Top) */}
            <img
              src="/topio-hat-wings.png"
              alt="Topio emblem crown"
              className="pointer-events-none absolute inset-0 z-20 h-full w-full object-contain"
              style={{
                opacity: hatP,
                transform: `translateY(${(1 - hatP) * -20}px) scale(${0.82 + hatP * 0.18})`,
              }}
            />

            {/* Beat 3a: Cutely Flowing Pastel Cursive "opio" revealed left-to-right */}
            <img
              src="/topio-opio-word.png"
              alt="opio"
              className="pointer-events-none absolute inset-0 z-10 h-full w-full object-contain"
              style={{
                opacity: opioP > 0.02 ? 1 : 0,
                clipPath: `inset(0 ${opioClipRightPct.toFixed(2)}% 0 0)`,
              }}
            />
          </div>

          {/* Beat 3b & 4: Unified 980x720 SVG Overlay for Thin Pencil Underline + Pencil + Cute Boy */}
          <svg
            viewBox="0 0 980 720"
            className="pointer-events-none absolute inset-0 z-30 h-full w-full overflow-visible"
          >
            <defs>
              <linearGradient id="magicUnderlineGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#60A5FA" stopOpacity="0.65" />
                <stop offset="50%" stopColor="#A78BFA" stopOpacity="0.72" />
                <stop offset="100%" stopColor="#F472B6" stopOpacity="0.75" />
              </linearGradient>
              <linearGradient id="pencilBodyGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="#A78BFA" />
                <stop offset="100%" stopColor="#38BDF8" />
              </linearGradient>
            </defs>

            {/* Very Thin, Very Light Magical Underline gliding from T side -> last 'o' */}
            {pencilDrawP > 0.01 && (
              <g>
                {/* Ultra-soft pastel aura beneath hairline */}
                <path
                  d={`M ${lineStart} ${lineY} Q ${(lineStart + lineEnd) / 2} ${lineY + 6} ${lineEnd} ${
                    lineY - 2
                  }`}
                  fill="none"
                  stroke="url(#magicUnderlineGrad)"
                  strokeWidth="6"
                  strokeLinecap="round"
                  opacity="0.16"
                  strokeDasharray={lineLen + 20}
                  strokeDashoffset={(1 - pencilDrawP) * (lineLen + 20)}
                />
                {/* Crisp hair-thin underline */}
                <path
                  d={`M ${lineStart} ${lineY} Q ${(lineStart + lineEnd) / 2} ${lineY + 6} ${lineEnd} ${
                    lineY - 2
                  }`}
                  fill="none"
                  stroke="url(#magicUnderlineGrad)"
                  strokeWidth="2.3"
                  strokeLinecap="round"
                  strokeDasharray={lineLen + 20}
                  strokeDashoffset={(1 - pencilDrawP) * (lineLen + 20)}
                />
              </g>
            )}

            {/* Very Thin Moving Magical Pencil shaped at underline tip */}
            {pencilVisible && (
              <g
                transform={`translate(${tipX}, ${
                  lineY - pencilLift * 24
                }) rotate(${-36 - pencilLift * 14})`}
                opacity={1 - pencilLift}
              >
                {/* Floating tiny magic dust dots around pencil tip */}
                <circle cx="-12" cy="-6" r="2.6" fill="#A78BFA" opacity="0.85" />
                <circle cx="-22" cy="4" r="2" fill="#38BDF8" opacity="0.75" />
                <circle cx="8" cy="-12" r="2.2" fill="#F472B6" opacity="0.8" />

                {/* Very thin sleek pencil body (local origin 0,0 = graphite tip!) */}
                <polygon points="0,0 13,-4.5 13,4.5" fill="#FDE68A" />
                <polygon points="0,0 5,-1.8 5,1.8" fill="#312E81" />
                <rect x="13" y="-4" width="66" height="8" rx="1.8" fill="url(#pencilBodyGrad)" />
                <rect x="13" y="-4" width="66" height="2.4" rx="1" fill="#FFFFFF" opacity="0.35" />
                {/* Ferrule + pastel eraser */}
                <rect x="79" y="-4" width="7" height="8" fill="#E2E8F0" />
                <rect x="86" y="-4" width="9" height="8" rx="3" fill="#FDA4AF" />
              </g>
            )}

            {/* Beat 4: Cute Little Student Boy Character popping down on the last 'o' side */}
            {boyRaw > 0.01 && (
              <g
                transform={`translate(876, ${548 + boyYOffset}) scale(${0.65 + boyBounce * 0.35})`}
                opacity={clamp01(boyRaw * 1.4)}
              >
                {/* Ground shadow */}
                <ellipse cx="0" cy="98" rx="34" ry="7" fill="#94A3B8" opacity="0.22" />

                {/* Shoes & Legs */}
                <rect x="-18" y="64" width="12" height="28" rx="6" fill="#334155" />
                <rect x="6" y="64" width="12" height="28" rx="6" fill="#334155" />
                <ellipse cx="-12" cy="92" rx="11" ry="6" fill="#6366F1" />
                <ellipse cx="12" cy="92" rx="11" ry="6" fill="#6366F1" />

                {/* Hoodie Torso */}
                <rect x="-27" y="16" width="54" height="54" rx="20" fill="#7C3AED" />
                <rect x="-16" y="22" width="32" height="26" rx="10" fill="#8B5CF6" opacity="0.5" />
                {/* Sky-blue Backpack Strap + Mini Notebook */}
                <path
                  d="M-16 18 L-12 68"
                  stroke="#38BDF8"
                  strokeWidth="6"
                  strokeLinecap="round"
                />
                {/* Cute waving right arm */}
                <path
                  d="M25 28 Q46 14 48 -4"
                  fill="none"
                  stroke="#7C3AED"
                  strokeWidth="12"
                  strokeLinecap="round"
                />
                <circle cx="48" cy="-6" r="7" fill="#FDBA8C" />
                {/* Left arm holding tiny pastel notebook */}
                <path
                  d="M-25 32 Q-38 46 -28 54"
                  fill="none"
                  stroke="#7C3AED"
                  strokeWidth="11"
                  strokeLinecap="round"
                />
                <rect
                  x="-38"
                  y="44"
                  width="20"
                  height="24"
                  rx="3"
                  fill="#F472B6"
                  stroke="#FFFFFF"
                  strokeWidth="2"
                  transform="rotate(-12 -28 56)"
                />

                {/* Cute Head */}
                <circle cx="0" cy="-14" r="30" fill="#FDE0C6" />
                {/* Rosy cheeks */}
                <ellipse cx="-17" cy="-8" rx="5.5" ry="3.2" fill="#FDA4AF" opacity="0.65" />
                <ellipse cx="17" cy="-8" rx="5.5" ry="3.2" fill="#FDA4AF" opacity="0.65" />
                {/* Happy Eyes */}
                <circle cx="-11" cy="-16" r="3.8" fill="#1E1B4B" />
                <circle cx="11" cy="-16" r="3.8" fill="#1E1B4B" />
                <circle cx="-9.7" cy="-17.5" r="1.3" fill="#FFFFFF" />
                <circle cx="12.3" cy="-17.5" r="1.3" fill="#FFFFFF" />
                {/* Cheerful Smile */}
                <path
                  d="M-8 -6 Q0 2 8 -6"
                  fill="none"
                  stroke="#9A3412"
                  strokeWidth="2.8"
                  strokeLinecap="round"
                />
                {/* Playful Hair Tuft */}
                <path
                  d="M-29 -18 C-30 -44 -8 -52 6 -48 C20 -52 32 -38 30 -18 C22 -28 10 -28 0 -30 C-10 -26 -20 -26 -29 -18 Z"
                  fill="#312E81"
                />
                <path
                  d="M-4 -47 Q4 -60 15 -49"
                  fill="none"
                  stroke="#312E81"
                  strokeWidth="6"
                  strokeLinecap="round"
                />
              </g>
            )}
          </svg>
        </div>

        {/* Gentle Tagline Pill Fade-In at Completion */}
        <p
          className="mt-1 text-center text-xs font-bold tracking-wide text-slate-600 transition-all duration-500 sm:text-sm"
          style={{
            opacity: clamp01((elapsedMs - 2250) / 480),
            transform: `translateY(${(1 - clamp01((elapsedMs - 2250) / 480)) * 8}px)`,
          }}
        >
          Your Study Studio · Opening Account Portal...
        </p>

        {soundEnabled && !audioUnlocked && (
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              unlockAudio();
            }}
            className="mt-3 inline-flex animate-pulse items-center gap-1.5 rounded-full border border-violet-200 bg-white/90 px-3.5 py-1 text-[11px] font-bold text-violet-700 shadow-xs transition hover:bg-violet-50"
          >
            <Volume2 className="h-3.5 w-3.5" />
            <span>Tap anywhere to hear magical chime</span>
          </button>
        )}
      </div>
    </div>
  );
}
