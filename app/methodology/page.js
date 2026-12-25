"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { Cpu, ChevronLeft, Activity, BookOpen } from "lucide-react";
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";
import { fetchData } from "../lib/data";

const TABS = [
  ["data", "1. Data"],
  ["features", "2. Seasonal features"],
  ["model", "3. Model"],
  ["evaluation", "4. Evaluation"],
  ["forecasts", "5. Forecasts"],
];

function Formula({ children }) {
  return (
    <div className="bg-[#05080f] text-emerald-300 font-mono text-xs p-3 rounded border border-slate-800 my-2 overflow-x-auto whitespace-pre">
      {children}
    </div>
  );
}

function Panel({ title, children }) {
  return (
    <div className="bg-[#090d16]/80 p-5 rounded-xl border border-slate-800 leading-relaxed text-sm text-slate-300 flex flex-col gap-2">
      <h3 className="text-base font-bold text-white">{title}</h3>
      {children}
    </div>
  );
}

export default function MethodologyPage() {
  const [activeTab, setActiveTab] = useState("data");
  const [summary, setSummary] = useState(null);

  useEffect(() => {
    fetchData("summary.json").then(setSummary).catch((err) => console.error(err));
  }, []);

  const m = summary?.model_metrics;
  const simulated = summary?.data_sources?.yields === "simulated";
  const fmt = (v, suffix = "") => (v != null ? `${v}${suffix}` : "—");

  return (
    <div className="min-h-screen bg-[#070a0f] text-slate-200 flex flex-col">
      <header className="border-b border-[rgba(38,55,83,0.4)] bg-[rgba(13,20,32,0.9)] sticky top-0 z-50 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 py-4 sm:px-6 lg:px-8 flex justify-between items-center gap-3">
          <div className="flex items-center gap-2">
            <Link href="/" aria-label="Back to the dashboard" className="text-slate-300 hover:text-white mr-2 flex items-center">
              <ChevronLeft className="w-5 h-5" />
            </Link>
            <Cpu className="text-emerald-500 w-6 h-6" aria-hidden="true" />
            <h1 className="text-lg sm:text-xl font-bold tracking-tight text-white glow-text">Methodology</h1>
          </div>
          <nav className="flex gap-3" aria-label="Main">
            <Link href="/" className="bg-[#0f1b2b] border border-slate-700 hover:border-slate-500 text-slate-100 font-bold text-xs px-3.5 py-1.5 rounded-lg">Dashboard</Link>
            <Link href="/performance" className="bg-[#0f1b2b] border border-slate-700 hover:border-slate-500 text-slate-100 font-bold text-xs px-3.5 py-1.5 rounded-lg flex items-center gap-1">
              <Activity className="w-3.5 h-3.5 text-emerald-400" aria-hidden="true" /> Performance
            </Link>
          </nav>
        </div>
      </header>

      <main className="flex-grow max-w-5xl w-full mx-auto px-4 py-8 sm:px-6 lg:px-8 flex flex-col gap-8">
        <section className="glass-panel p-6 sm:p-8 flex flex-col gap-3">
          <div className="flex items-center gap-2">
            <BookOpen className="text-emerald-400 w-5 h-5" aria-hidden="true" />
            <span className="text-xs font-bold text-emerald-300 uppercase tracking-widest font-mono">How CropPred works</span>
          </div>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">From monthly weather to district yield estimates</h2>
          <p className="text-slate-300 text-sm leading-relaxed">
            Each district&apos;s yield is modelled as a baseline built from its past yields (chosen by cross-validation)
            plus a weather effect learned from how unusual each season&apos;s weather was.
            Cross-validation decides how much weight the weather effect gets, and every accuracy number is reported next
            to simple baselines.
          </p>
          {simulated && (
            <p className="text-amber-200 text-sm leading-relaxed">
              The yield labels are currently simulated, so the method is real but the results are a demonstration.
            </p>
          )}
        </section>

        <div role="tablist" aria-label="Methodology sections" className="flex border-b border-slate-800 overflow-x-auto gap-2">
          {TABS.map(([id, label]) => (
            <button
              key={id}
              role="tab"
              id={`tab-${id}`}
              aria-selected={activeTab === id}
              aria-controls={`panel-${id}`}
              onClick={() => setActiveTab(id)}
              className={`py-3 px-4 text-xs font-bold uppercase tracking-wider whitespace-nowrap border-b-2 ${
                activeTab === id ? "border-emerald-500 text-emerald-300" : "border-transparent text-slate-300 hover:text-white"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <section role="tabpanel" id={`panel-${activeTab}`} aria-labelledby={`tab-${activeTab}`} className="flex flex-col gap-5">
          {activeTab === "data" && (
            <>
              <Panel title="Yield labels">
                <p>
                  One row per district (64), season (Aus, Aman, Boro) and harvest year, with rice area, production and yield.
                  {simulated
                    ? " Right now these come from src/fetch/simulate_bbs.py, which multiplies a season base yield by a district factor and a national year factor and adds 2% noise. Weather plays no part."
                    : " They are the district Total Aus, Total Aman and Total Boro tables of the BBS Yearbook of Agricultural Statistics (editions 2012-2025), extracted from the PDFs by src/fetch/fetch_bbs_yearbooks.py. Where two editions report a year the revised figure is kept, and records whose area, yield and production disagree are dropped. District-seasons under 500 ha are left out of the model."}
                </p>
                <p>To refresh them:</p>
                <Formula>{"make fetch-yields\nmake pipeline"}</Formula>
              </Panel>
              <Panel title="Weather">
                <p>
                  Monthly NASA POWER data (temperature, rainfall, humidity, radiation, surface and root-zone soil wetness,
                  evapotranspiration, wind) at each district&apos;s centroid, fetched by src/fetch/fetch_nasa.py. The fetcher
                  stops with an error if the API fails or returns missing values; it never substitutes generated weather.
                </p>
              </Panel>
              <Panel title="Reproducibility">
                <p>
                  The raw inputs are committed in data/raw/ with a SHA-256 checksum and source for each file in
                  data/raw/MANIFEST.json. Dependencies are pinned, and CI reruns <code>make pipeline</code> on every change
                  and fails if the published data would differ.
                </p>
              </Panel>
            </>
          )}

          {activeTab === "features" && (
            <>
              <Panel title="Season calendar">
                <p>Weather is averaged or summed over each season&apos;s months, relative to the harvest year:</p>
                <Formula>{"Aus   April to August\nAman  July to December\nBoro  December of the previous year to May"}</Formula>
                <p>Because every month of the season is used, a prediction is an end-of-season estimate, available after harvest.</p>
              </Panel>
              <Panel title="Derived indicators">
                <Formula>{"Growing degree days  GDD = Σ max((Tmax + Tmin)/2 − 10 °C, 0) × 30.4 days"}</Formula>
                <Formula>{"Day-night range      DTR = mean(Tmax − Tmin)"}</Formula>
                <Formula>{"Potential ET (Hargreaves-Samani) = Σ 0.0023 × (T + 17.8) × √(Tmax − Tmin) × Ra × 30.4"}</Formula>
                <Formula>{"Flood index    = max(0, (surface soil wetness − 0.82) × 50)   Aus and Aman only\nDrought index  = max(0, (0.50 − root-zone soil wetness) × 50)  Boro only"}</Formula>
              </Panel>
              <Panel title="Anomalies">
                <p>
                  The weather model sees each feature as its difference from that district&apos;s own average for the
                  season. It can learn &quot;a wetter Aman than usual&quot;, but not which district it is looking at.
                </p>
              </Panel>
            </>
          )}

          {activeTab === "model" && (
            <>
              <Panel title="Base + weather anomaly">
                <Formula>{"yield = base(district, season, year) + w × weather_effect(anomalies)"}</Formula>
                <p>
                  Nine bases use no weather, the thesis&apos;s seven plus two: a trend line per district and season;
                  persistence (last observed yield); persistence with the season&apos;s mean yearly gain (drift); persistence
                  with the district&apos;s own slope; three blends of persistence-with-drift and the trend line; persistence with
                  bounce-back; and a smoothed level with drift, which treats official yields as a slowly moving level seen
                  through crop-cut noise and moves only part of the way toward each new figure (the share is fitted per
                  season). Rolling cross-validation picks one (current: <strong className="text-white">{m?.base ?? "trend"}</strong>).
                  The weather effect is an XGBoost
                  model (depth 3, 300 trees, learning rate 0.03) fitted to what the base leaves unexplained, after removing each season&apos;s average, so it cannot pass off the yearly gain as weather.
                </p>
                <p>
                  The thesis reports a different model: a blend of 0.75 × (last observed yield + yearly gain) and 0.25 × the
                  trend line, chosen from its seven bases (2022–2025 RMSE 0.211 t/ha, R² 93.96%). Its results and code are in{" "}
                  <a href="https://github.com/tahmidxp96/CropPred/blob/main/paper/README.md" className="text-emerald-300 hover:text-emerald-200">the paper folder of the repository</a>.
                  Both find that weather adds no detectable skill.
                </p>
              </Panel>
              <Panel title="How much to trust the weather">
                <p>
                  The weight w is chosen from 0, 0.25, 0.5, 0.75 and 1 by rolling cross-validation. Current value:{" "}
                  <strong className="text-white">{fmt(m?.weather_weight)}</strong>.
                  {m?.weather_weight === 0 && " The weather model did not improve held-out predictions, so it is switched off and predictions are the base."}
                </p>
                {m?.weather_weight_cv_rmse && (
                  <div style={{ width: "100%", height: 180 }}>
                    <ResponsiveContainer>
                      <BarChart data={Object.entries(m.weather_weight_cv_rmse).map(([w, v]) => ({ w, v }))} margin={{ top: 5, right: 5, left: 0, bottom: 5 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(38,55,83,0.25)" />
                        <XAxis dataKey="w" stroke="#94a3b8" tick={{ fontSize: 10 }} label={{ value: "weather weight", position: "insideBottom", offset: -2, fill: "#94a3b8", fontSize: 10 }} />
                        <YAxis stroke="#94a3b8" tick={{ fontSize: 10 }} domain={["auto", "auto"]} />
                        <Tooltip contentStyle={{ backgroundColor: "#090d16", borderColor: "rgba(38,55,83,0.5)", color: "#f1f5f9" }} />
                        <Bar dataKey="v" name="CV RMSE (t/ha)" fill="#10b981" />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </Panel>
              <Panel title="Error-feedback correction">
                <p>
                  A correction that adds {fmt(m?.kalman?.gain)} × last year&apos;s error is tested on out-of-fold errors.
                  CV RMSE is {fmt(m?.kalman?.cv_rmse_with)} with it and {fmt(m?.kalman?.cv_rmse_without)} without, so it is{" "}
                  <strong className="text-white">{m?.kalman?.applied ? "applied" : "not applied"}</strong>.
                </p>
              </Panel>
              <Panel title="What was removed and why">
                <ul className="list-disc pl-5 flex flex-col gap-1">
                  <li>The three-model voting ensemble: a single regularised model on anomalies is simpler and does as well.</li>
                  <li>Rice area as a feature: it is not known before harvest.</li>
                  <li>The division-level prior: it was trained on annual data, fed seasonal inputs, and carried no weight.</li>
                  <li>The 1995–2014 baseline: covered only 17 of 64 districts and is replaced by each district&apos;s own trend.</li>
                </ul>
              </Panel>
            </>
          )}

          {activeTab === "evaluation" && (
            <>
              <Panel title="Rolling cross-validation">
                <p>Each fold trains on every earlier year and predicts one year. Mean R²: {fmt(m?.cv?.mean_r2, "%")}.</p>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm font-mono">
                    <thead>
                      <tr className="text-xs uppercase text-slate-400 border-b border-slate-700">
                        <th scope="col" className="py-2 px-3">Validation year</th>
                        <th scope="col" className="py-2 px-3 text-right">R² (%)</th>
                        <th scope="col" className="py-2 px-3 text-right">RMSE (t/ha)</th>
                        <th scope="col" className="py-2 px-3 text-right">MAE (t/ha)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800">
                      {(m?.cv?.folds || []).map((f) => (
                        <tr key={f.val_year}>
                          <th scope="row" className="py-2 px-3 font-semibold">{f.val_year}</th>
                          <td className="py-2 px-3 text-right">{f.r2}</td>
                          <td className="py-2 px-3 text-right">{f.rmse}</td>
                          <td className="py-2 px-3 text-right">{f.mae}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Panel>
              <Panel title="Held-out test years">
                <p>
                  Trained on {m?.train_years?.join("–")} and scored on {m?.test_years?.join("–")}: R² {fmt(m?.test?.r2, "%")},
                  RMSE {fmt(m?.test?.rmse)} t/ha. Pooled R² is high mainly because Boro yields are about twice Aus yields,
                  so the <Link className="text-emerald-300 underline" href="/performance">Performance page</Link> compares
                  the model with a trend line, district averages and last year&apos;s yield, and reports R² within each
                  season and on year-to-year anomalies.
                </p>
              </Panel>
            </>
          )}

          {activeTab === "forecasts" && (
            <>
              <Panel title="Final model">
                <p>After evaluation the model is refit on every observed year ({m?.observed_years?.join("–")}) before forecasting.</p>
              </Panel>
              <Panel title="Nowcast">
                <p>
                  For a year with weather but no yield yet ({summary ? summary.last_observed_year + 1 : "—"}), the
                  prediction uses that year&apos;s real weather. The 80% band is the 10th to 90th percentile of the
                  model&apos;s held-out errors for the season.
                </p>
              </Panel>
              <Panel title="Scenario years">
                <p>
                  Later years have no weather yet, so the trend is extended and the weather effect is computed for every
                  past weather year in turn (analog years). The value shown is the median; the band combines the spread
                  across analog years with the held-out errors, scaled by √(years ahead). No random noise is added.
                </p>
              </Panel>
              <Panel title="Area and production">
                <Formula>{"production = last observed area × predicted yield"}</Formula>
                <p>
                  About 85% of the year-to-year change in district production is a change in planted area. Last year&apos;s
                  area was the best area forecast among everything tested (prices, the 2020 COVID year, HYV/hybrid share,
                  competing rabi crops, recent trends; see the Performance page). The production band is the 10th to 90th
                  percentile of held-out production errors for the season, scaled by √(years ahead).
                </p>
              </Panel>
            </>
          )}
        </section>
      </main>

      <footer className="border-t border-slate-800 bg-[#070a0f] py-6 text-center text-xs text-slate-400">
        © {new Date().getFullYear()} CropPred. Developed by tahmidxp96 | Made with Antigravity.
      </footer>
    </div>
  );
}
