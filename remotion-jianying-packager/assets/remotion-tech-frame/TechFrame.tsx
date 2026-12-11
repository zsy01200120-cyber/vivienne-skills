import type {CSSProperties, ReactNode} from "react";
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from "remotion";
import {TECH_COLORS, TECH_FONT} from "./theme";

type TechFrameProps = {
  children: ReactNode;
  label?: string;
  contentStyle?: CSSProperties;
};

const HEX = "0123456789ABCDEF";

export const TechFrame: React.FC<TechFrameProps> = ({
  children,
  label = "CONTENT SIGNAL / ANALYSIS",
  contentStyle,
}) => {
  const frame = useCurrentFrame();
  const {durationInFrames, fps} = useVideoConfig();
  const seconds = Math.floor(frame / fps);
  const progress = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [0, 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill style={{backgroundColor: TECH_COLORS.background, overflow: "hidden", fontFamily: TECH_FONT}}>
      <div
        style={{
          position: "absolute",
          inset: 0,
          opacity: 0.22,
          backgroundImage:
            "linear-gradient(rgba(105,234,255,.08) 1px, transparent 1px), linear-gradient(90deg, rgba(155,108,255,.07) 1px, transparent 1px)",
          backgroundSize: "42px 42px",
          transform: `translate(${-((frame * 0.18) % 42)}px, ${-((frame * 0.12) % 42)}px)`,
        }}
      />
      {Array.from({length: 38}, (_, index) => {
        const topRow = index < 19;
        const slot = index % 19;
        return (
          <span
            key={index}
            style={{
              position: "absolute",
              left: 18 + slot * 68,
              top: topRow ? 12 : 688,
              color: index % 5 === 0 ? TECH_COLORS.cyan : TECH_COLORS.muted,
              fontFamily: "Consolas, monospace",
              fontSize: index % 4 === 0 ? 20 : 11,
              opacity: 0.18 + (index % 3) * 0.08,
            }}
          >
            {HEX[(index + Math.floor(frame / 10)) % HEX.length]}
          </span>
        );
      })}

      <div
        style={{
          position: "absolute",
          left: 60,
          top: 44,
          width: 1160,
          height: 632,
          overflow: "hidden",
          borderRadius: 16,
          background: "#101018",
          ...contentStyle,
        }}
      >
        {children}
      </div>

      <div
        style={{
          position: "absolute",
          left: 58,
          top: 42,
          width: 1164,
          height: 636,
          border: `2px solid rgba(105,234,255,${0.58 + Math.sin(frame / 16) * 0.1})`,
          borderRadius: 18,
          boxShadow: "0 0 16px rgba(105,234,255,.36), inset 0 0 20px rgba(105,234,255,.12)",
          pointerEvents: "none",
        }}
      />
      <div style={{position: "absolute", left: 78, top: 22, display: "flex", gap: 10, alignItems: "center"}}>
        <div style={{width: 7, height: 7, borderRadius: 7, background: TECH_COLORS.cyan, boxShadow: `0 0 12px ${TECH_COLORS.cyan}`}} />
        <span style={{fontSize: 13, color: TECH_COLORS.muted}}>{label}</span>
      </div>
      <div style={{position: "absolute", right: 78, top: 22, fontSize: 13, color: TECH_COLORS.muted}}>
        {fps} FPS&nbsp;&nbsp;|&nbsp;&nbsp;{String(Math.floor(seconds / 60)).padStart(2, "0")}:{String(seconds % 60).padStart(2, "0")}
      </div>
      <div style={{position: "absolute", left: 76, bottom: 22, width: 1128, height: 2, background: "rgba(255,255,255,.09)"}}>
        <div style={{width: `${progress}%`, height: "100%", background: `linear-gradient(90deg, ${TECH_COLORS.violet}, ${TECH_COLORS.cyan})`, boxShadow: `0 0 10px ${TECH_COLORS.cyan}`}} />
      </div>
    </AbsoluteFill>
  );
};
