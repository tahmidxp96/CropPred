"use client";

import { useState } from "react";

// Perceptually even, colour-blind-safe sequential scale (viridis stops).
const STOPS = ["#440154", "#3b528b", "#21918c", "#5ec962", "#fde725"];

function hexToRgb(h) {
  const n = parseInt(h.slice(1), 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

export function colorFor(value, [min, max]) {
  if (value == null || !Number.isFinite(value)) return "#1e293b";
  const t = max > min ? Math.min(1, Math.max(0, (value - min) / (max - min))) : 0.5;
  const pos = t * (STOPS.length - 1);
  const i = Math.min(STOPS.length - 2, Math.floor(pos));
  const f = pos - i;
  const a = hexToRgb(STOPS[i]);
  const b = hexToRgb(STOPS[i + 1]);
  const c = a.map((v, k) => Math.round(v + (b[k] - v) * f));
  return `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
}

export default function DistrictMap({ shapes, values, domain, selected, onSelect, caption }) {
  const [hovered, setHovered] = useState(null);
  if (!shapes) return null;
  const focus = hovered ?? selected;
  const fmt = (v) => (v == null ? "no data" : `${v.toFixed(2)} t/ha`);

  return (
    <figure className="w-full">
      <div className="relative">
        <svg
          viewBox={shapes.viewBox}
          className="w-full h-auto max-h-[480px]"
          role="group"
          aria-label={`Map of predicted yield by district. ${caption}`}
        >
          {Object.entries(shapes.districts).map(([name, d]) => {
            const isSelected = name === selected;
            return (
              <path
                key={name}
                d={d}
                fill={colorFor(values[name], domain)}
                stroke={isSelected ? "#ffffff" : "rgba(7,10,15,0.85)"}
                strokeWidth={isSelected ? 1.6 : 0.5}
                tabIndex={0}
                role="button"
                aria-pressed={isSelected}
                aria-label={`${name}: ${fmt(values[name])}`}
                className="cursor-pointer outline-none focus-visible:stroke-amber-300"
                onClick={() => onSelect(name)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") {
                    e.preventDefault();
                    onSelect(name);
                  }
                }}
                onMouseEnter={() => setHovered(name)}
                onMouseLeave={() => setHovered(null)}
                onFocus={() => setHovered(name)}
                onBlur={() => setHovered(null)}
              >
                <title>{`${name}: ${fmt(values[name])}`}</title>
              </path>
            );
          })}
          {/* Draw the selected outline last so it is not hidden by neighbours */}
          {selected && shapes.districts[selected] && (
            <path d={shapes.districts[selected]} fill="none" stroke="#ffffff" strokeWidth={1.6} pointerEvents="none" />
          )}
        </svg>
        {focus && (
          <div className="absolute top-2 left-2 bg-slate-950/90 border border-slate-700 rounded px-2.5 py-1.5 text-xs" aria-live="polite">
            <span className="font-semibold text-white">{focus}</span>{" "}
            <span className="font-mono text-slate-200">{fmt(values[focus])}</span>
          </div>
        )}
      </div>
      <figcaption className="mt-2 flex flex-col gap-1.5 text-xs text-slate-300">
        <div className="flex items-center gap-2">
          <span className="font-mono">{domain[0].toFixed(1)}</span>
          <div
            className="h-2.5 flex-1 rounded"
            style={{ background: `linear-gradient(to right, ${STOPS.join(", ")})` }}
            aria-hidden="true"
          />
          <span className="font-mono">{domain[1].toFixed(1)}</span>
          <span className="text-slate-400">t/ha</span>
        </div>
        <span className="text-slate-400">{caption}</span>
        <span className="text-[11px] text-slate-500">{shapes.attribution}</span>
      </figcaption>
    </figure>
  );
}
