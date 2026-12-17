"use client";

import React, { useEffect, useState } from "react";
import { Layers, ListChecks } from "lucide-react";
import { fetchData } from "../lib/data";

// Production (area x yield) scores and the out-of-sample factor tests.
// Reads summary.json (model_metrics.production) and factor_tests.json.
export default function ProductionAndFactors({ production }) {
  const [factors, setFactors] = useState(null);

  useEffect(() => {
    fetchData("factor_tests.json").then(setFactors).catch(() => setFactors(null));
  }, []);

  return (
    <>
      {production && (
        <section className="glass-panel p-6">
          <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-2 flex items-center gap-2">
            <Layers className="text-emerald-500 w-4 h-4" aria-hidden="true" /> Production = area × yield ({production.test_years.join("–")})
          </h3>
          <p className="text-xs text-slate-300 leading-relaxed mb-4">
            Most of the year-to-year change in a district&apos;s production is a change in planted area, not yield. Area is
            forecast as last year&apos;s area, which no tested factor beat (table below), and multiplied by the predicted yield.
            Last year&apos;s area misses {production.area_test.wape_pct}% of total area on the held-out years. WAPE is the share
            of total production missed, summed over district-seasons.
          </p>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm border-collapse">
              <thead>
                <tr className="border-b border-slate-700 text-slate-300 text-xs uppercase tracking-wider">
                  <th scope="col" className="py-2 px-3">Predictor</th>
                  <th scope="col" className="py-2 px-3 text-right">WAPE (%)</th>
                  <th scope="col" className="py-2 px-3 text-right">RMSE (t)</th>
                  <th scope="col" className="py-2 px-3 text-right">R² (%)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 font-mono">
                {production.baselines.map((b, i) => (
                  <tr key={b.name} className={i === 0 ? "text-emerald-300 font-bold" : "text-slate-200"}>
                    <th scope="row" className="py-2 px-3 font-sans font-semibold">{b.name}</th>
                    <td className="py-2 px-3 text-right">{b.wape_pct.toFixed(2)}</td>
                    <td className="py-2 px-3 text-right">{b.rmse_t.toLocaleString()}</td>
                    <td className="py-2 px-3 text-right">{b.r2.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <dl className="grid grid-cols-3 gap-4 mt-5 text-xs">
            {Object.entries(production.test_wape_by_season || {}).map(([season, w]) => (
              <div key={season} className="bg-[#0b0e14] border border-slate-800 p-3 rounded">
                <dt className="text-slate-400 uppercase tracking-wider">WAPE within {season}</dt>
                <dd className="text-white font-mono text-base mt-1">{w}%</dd>
              </div>
            ))}
          </dl>
          {production.national_test?.length > 0 && (
            <p className="text-xs text-slate-300 mt-4">
              National totals, predicted vs BBS:{" "}
              {production.national_test.map((r) => `${r.season} ${r.year} ${r.error_pct > 0 ? "+" : ""}${r.error_pct}%`).join(", ")}.
            </p>
          )}
        </section>
      )}

      {factors && (
        <section className="glass-panel p-6">
          <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-2 flex items-center gap-2">
            <ListChecks className="text-emerald-500 w-4 h-4" aria-hidden="true" /> Which factors were tested
          </h3>
          <p className="text-xs text-slate-300 leading-relaxed mb-4">
            Each factor is known before planting. Cross-validation ({factors.cv_years.join("–")}, each year predicted from
            earlier years) decides what is kept: it must cut the CV error by at least {factors.min_cv_gain_pct}%. The held-out
            years ({factors.test_years.join("–")}) are shown for every factor. Sources: BBS Yearbooks of Agricultural Statistics
            (district HYV/hybrid area, wheat, maize, potato, tobacco and mustard area; national crop prices).
          </p>
          {[
            ["Area", factors.area.rows, "log_rmse", "Log RMSE"],
            ["Yield", factors.yield.rows, "rmse_tha", "RMSE (t/ha)"],
          ].map(([title, rows, key, label]) => (
            <div key={title} className="overflow-x-auto mb-5">
              <table className="w-full text-left text-sm border-collapse">
                <caption className="text-left text-xs text-slate-400 uppercase tracking-wider pb-2">{title}</caption>
                <thead>
                  <tr className="border-b border-slate-700 text-slate-300 text-xs uppercase tracking-wider">
                    <th scope="col" className="py-2 px-3">Factor</th>
                    <th scope="col" className="py-2 px-3 text-right">CV {label}</th>
                    <th scope="col" className="py-2 px-3 text-right">Test {label}</th>
                    <th scope="col" className="py-2 px-3 text-center">Kept</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800 font-mono">
                  {rows.map((r) => (
                    <tr key={r.factor} className={r.kept ? "text-emerald-300" : "text-slate-200"}>
                      <th scope="row" className="py-2 px-3 font-sans font-normal">{r.factor}</th>
                      <td className="py-2 px-3 text-right">{r.cv[key].toFixed(4)}</td>
                      <td className="py-2 px-3 text-right">{r.test[key].toFixed(4)}</td>
                      <td className="py-2 px-3 text-center font-sans">{r.kept ? "yes" : "no"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ))}
          <p className="text-xs text-slate-300">
            Same-year links a forecast cannot use: district Boro area change vs the change in all rabi crops r ={" "}
            {factors.same_year.boro_area_vs_rabi_crop_area["all rabi crops"].r} (wheat{" "}
            {factors.same_year.boro_area_vs_rabi_crop_area.wheat.r}, maize {factors.same_year.boro_area_vs_rabi_crop_area.maize.r});
            yield change vs the change in HYV/hybrid share r ={" "}
            {Object.entries(factors.same_year.yield_change_vs_modern_variety_share_change).map(([s, v]) => `${s} ${v.r}`).join(", ")}.
          </p>
        </section>
      )}
    </>
  );
}
