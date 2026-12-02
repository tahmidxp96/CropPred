"use client";

import { useEffect, useState } from "react";
import { AlertTriangle } from "lucide-react";
import { fetchData } from "../lib/data";

// Shown on every page while the yield labels come from src/fetch/simulate_bbs.py.
// It disappears automatically once real BBS yields are imported and the pipeline rerun.
export default function SimulatedDataBanner() {
  const [source, setSource] = useState(null);

  useEffect(() => {
    fetchData("summary.json")
      .then((s) => setSource(s?.data_sources?.yields ?? null))
      .catch(() => setSource(null));
  }, []);

  if (source !== "simulated") return null;
  return (
    <div role="alert" className="bg-amber-500/15 border-b border-amber-500/40 text-amber-200 text-sm">
      <div className="max-w-7xl mx-auto px-4 py-2.5 sm:px-6 lg:px-8 flex items-start gap-2">
        <AlertTriangle className="w-4 h-4 mt-0.5 shrink-0 text-amber-400" aria-hidden="true" />
        <p>
          <strong>Demo data:</strong> the district yields on this site are simulated by a formula, not taken from
          BBS yearbooks, so accuracy figures and forecasts show how the pipeline works, not real-world skill. Weather
          inputs are real NASA POWER data.
        </p>
      </div>
    </div>
  );
}
