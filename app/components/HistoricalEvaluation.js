"use client";

import { useEffect, useState } from "react";
import { Database } from "lucide-react";
import { fetchData } from "../lib/data";

function Table({ rows, highlight }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm border-collapse">
        <thead>
          <tr className="border-b border-slate-700 text-slate-300 text-xs uppercase tracking-wider">
            <th scope="col" className="py-2 px-3">Predictor</th>
            <th scope="col" className="py-2 px-3 text-right">R² (%)</th>
            <th scope="col" className="py-2 px-3 text-right">RMSE (t/ha)</th>
            <th scope="col" className="py-2 px-3 text-right">MAE (t/ha)</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800 font-mono">
          {[...rows].sort((a, b) => a.rmse - b.rmse).map((b) => (
            <tr key={b.name} className={b.name === highlight ? "text-emerald-300 font-bold" : "text-slate-200"}>
              <th scope="row" className="py-2 px-3 font-sans font-semibold">{b.name}</th>
              <td className="py-2 px-3 text-right">{b.r2.toFixed(2)}</td>
              <td className="py-2 px-3 text-right">{b.rmse.toFixed(4)}</td>
              <td className="py-2 px-3 text-right">{b.mae.toFixed(4)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// Results on the real 2005-2014 district yields (public/data/historical_evaluation.json).
export default function HistoricalEvaluation() {
  const [h, setH] = useState(null);
  useEffect(() => {
    fetchData("historical_evaluation.json").then(setH).catch(() => setH(null));
  }, []);
  if (!h) return null;

  const [trainStart, trainEnd] = h.train_years;
  const [testStart, testEnd] = h.test_years;
  const m = h.model_metrics;

  return (
    <section className="glass-panel p-6" aria-labelledby="historical-heading">
      <h3 id="historical-heading" className="text-sm font-bold text-white uppercase tracking-wider mb-2 flex items-center gap-2">
        <Database className="text-sky-400 w-4 h-4" aria-hidden="true" /> Test on real yields ({h.years[0]}–{h.years[1]})
      </h3>
      <p className="text-xs text-slate-300 leading-relaxed mb-4">
        {h.rows} district-season-years of BBS rice yields for {h.districts.length} districts, from the supplied {h.years[0]}–{h.years[1]} table.
        Trained on {trainStart}–{trainEnd}, scored on {testStart}–{testEnd}. {h.dropped.length} rows were left out as blank, implausible
        (likely typos) or too short to fit a trend.
      </p>
      {m ? (
        <>
          <Table rows={m.baselines} highlight="CropPred model" />
          <p className="text-xs text-slate-300 mt-4">
            Weather weight chosen by cross-validation: <span className="font-mono">{m.weather_weight}</span>. Anomaly R²:{" "}
            <span className="font-mono">{m.test_anomaly_r2}%</span>.{" "}
            {m.weather_weight === 0
              ? "With weight 0, weather plays no part in these predictions: the model's result comes from past yields alone."
              : "To judge what weather adds, compare the model with last year's yield plus season drift, not with the trend alone."}
          </p>
        </>
      ) : (
        <>
          <Table rows={h.baselines_no_weather} />
          <p className="text-xs text-amber-200 mt-4">
            Only the no-weather predictors are scored so far: weather for {h.years[0] - 1}–{h.years[1]} has not been downloaded yet.
          </p>
        </>
      )}
      <p className="text-[11px] text-slate-500 mt-3">
        Districts: {h.districts.join(", ")}. Weather is taken at each current district&apos;s centroid; some of these may be
        greater-district totals in the source table.
      </p>
    </section>
  );
}
