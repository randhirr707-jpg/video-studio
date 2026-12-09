import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

export const PromoVideo: React.FC<{ headline: string; subtext: string }> = ({
  headline,
  subtext,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const scale = spring({ frame, fps, config: { damping: 14, stiffness: 120 } });
  const opacity = interpolate(frame, [0, 20], [0, 1], { extrapolateRight: "clamp" });

  return (
    <AbsoluteFill
      style={{
        background: "linear-gradient(160deg, #0f172a 0%, #1e1b4b 55%, #312e81 100%)",
        justifyContent: "center",
        alignItems: "center",
        fontFamily: "sans-serif",
        padding: 80,
      }}
    >
      <div
        style={{
          transform: `scale(${scale})`,
          opacity,
          backgroundColor: "rgba(15, 23, 42, 0.85)",
          border: "3px solid #38bdf8",
          borderRadius: 36,
          padding: "70px 60px",
          textAlign: "center",
          width: "100%",
        }}
      >
        <div style={{ color: "#38bdf8", fontSize: 34, fontWeight: 700, letterSpacing: 4 }}>
          CLOUD RENDER
        </div>
        <h1 style={{ color: "#f8fafc", fontSize: 78, margin: "28px 0" }}>{headline}</h1>
        <p style={{ color: "#cbd5e1", fontSize: 42, lineHeight: 1.4 }}>{subtext}</p>
      </div>
    </AbsoluteFill>
  );
};
