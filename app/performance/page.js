"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { 
  ArrowLeft, Cpu, Activity, Award, CheckCircle, BarChart2, 
  TrendingUp, HelpCircle, Layers, RefreshCw, Compass
} from "lucide-react";
import { 
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, 
  ResponsiveContainer, ScatterChart, Scatter, ReferenceLine, 
  LineChart, Line, Cell
} from "recharts";
import { fetchData } from "../lib/data";
import HistoricalEvaluation from "../components/HistoricalEvaluation";
import ProductionAndFactors from "../components/ProductionAndFactors";

export default function PerformanceHub() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [districtView, setDistrictView] = useState("best"); // "best" or "worst"

  useEffect(() => {
    Promise.all([fetchData("performance_metrics.json"), fetchData("summary.json")])
      .then(([perf, summary]) => {
        if (!summary.model_metrics) throw new Error("Model metrics missing from summary.json");
        setData({ ...perf, model_metrics: summary.model_metrics, data_sources: summary.data_sources });
        setLoading(false);
      })
      .catch(err => {
        console.error(err);
        setError(err.message);
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-[#070a0f] text-slate-200 flex flex-col justify-center items-center gap-4">
        <RefreshCw className="w-8 h-8 text-emerald-500 animate-spin" />
        <span className="text-sm font-semibold tracking-wider font-mono">Loading Performance Metrics...</span>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="min-h-screen bg-[#070a0f] text-slate-200 flex flex-col justify-center items-center gap-4">
        <span className="text-rose-500 font-bold">Error: {error || "No data available"}</span>
        <Link href="/" className="bg-[#0f1b2b] border border-slate-800 text-slate-200 px-4 py-2 rounded-lg text-xs font-bold">
          Return to Dashboard
        </Link>
      </div>
    );
  }

  const { scatter_points, residual_distribution, district_mae, global_metrics, model_metrics, data_sources } = data;
  const baselines = model_metrics.baselines || [];
  const bestBaseline = baselines.filter(b => b.name !== "CropPred model").sort((a, b) => a.rmse - b.rmse)[0];
  const [testStart, testEnd] = model_metrics.test_years;
  const simulated = data_sources?.yields === "simulated";
  // R², RMSE, MAE and CV come from summary.json (written by train_model.py); MAPE from the performance export
  const test_metrics = model_metrics.test;
  const cv_folds = model_metrics.cv.folds;

  // Filter district error rankings
  const rankedDistricts = districtView === "best" 
    ? district_mae.slice(0, 15) // Top 15 lowest error
    : [...district_mae].reverse().slice(0, 15); // Top 15 highest error

  return (
    <div className="min-h-screen bg-[#070a0f] text-slate-200 flex flex-col">
      {/* Header Bar */}
      <header className="border-b border-[rgba(38,55,83,0.4)] bg-[rgba(13,20,32,0.9)] sticky top-0 z-50 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 py-4 sm:px-6 lg:px-8 flex justify-between items-center">
          <div className="flex items-center gap-2">
            <Link href="/" aria-label="Back to the dashboard" className="text-slate-300 hover:text-white transition-all mr-2 flex items-center">
              <ArrowLeft className="w-5 h-5" />
            </Link>
            <Activity className="text-emerald-500 w-6 h-6" aria-hidden="true" />
            <h1 className="text-lg sm:text-xl font-bold tracking-tight text-white glow-text">
              Model performance
            </h1>
          </div>
          <div className="flex gap-3">
            <Link href="/" className="bg-[#0f1b2b] border border-slate-800 hover:border-slate-700 text-slate-200 font-bold text-xs px-3.5 py-1.5 rounded-lg transition-all shadow-md">
              Dashboard
            </Link>
            <Link href="/methodology" className="bg-[#0f1b2b] border border-slate-800 hover:border-slate-700 text-slate-200 font-bold text-xs px-3.5 py-1.5 rounded-lg transition-all shadow-md">
              Methodology
            </Link>
          </div>
        </div>
      </header>

      <main className="flex-grow max-w-7xl w-full mx-auto px-4 py-8 sm:px-6 lg:px-8 flex flex-col gap-8">
        
        {/* Academic Overview Banner */}
        <section className="glass-panel p-6 sm:p-8 flex flex-col md:flex-row justify-between items-start md:items-center gap-6">
          <div className="max-w-2xl">
            <div className="flex items-center gap-2 mb-2">
              <Award className="text-emerald-400 w-5 h-5" />
              <span className="text-xs font-bold text-emerald-400 uppercase tracking-widest font-mono">Evaluation Study</span>
            </div>
            <h2 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
              How well does the model do?
            </h2>
            <p className="text-slate-300 text-sm mt-2 leading-relaxed">
              The model was trained on {model_metrics.train_years.join("–")} and scored on {testStart}–{testEnd}, which it never saw. Because Boro yields are about twice Aus yields, any model that knows the season scores a high R², so the table below compares it with simple predictors that use no weather at all.
            </p>
            <p className="text-slate-400 text-xs mt-2 leading-relaxed">
              The thesis reports a different model (test RMSE 0.211 t/ha, R² 93.96%). See{" "}
              <a href="https://github.com/tahmidxp96/CropPred/blob/main/paper/README.md" className="text-emerald-300 hover:text-emerald-200">how the two compare</a>.
              Neither finds any detectable skill from weather.
            </p>
            {simulated && (
              <p className="text-amber-200 text-sm mt-2 leading-relaxed">
                The yields are currently simulated and do not depend on weather, so these numbers test the pipeline, not real-world skill.
              </p>
            )}
          </div>
          <div className="bg-[#0d1522] border border-slate-800 p-4 rounded-xl flex items-center gap-4 w-full md:w-auto">
            <div className="bg-emerald-500/10 border border-emerald-500/20 p-2.5 rounded-lg text-emerald-400">
              <Cpu className="w-6 h-6" />
            </div>
            <div>
              <span className="text-xs text-slate-400 block uppercase tracking-wider font-mono">Test R²</span>
              <span className="text-xl font-bold text-white font-mono block">{test_metrics.r2}%</span>
              <span className="text-xs text-slate-300">RMSE {test_metrics.rmse} t/ha</span>
            </div>
          </div>
        </section>

        {/* Global Evaluation Cards */}
        <section className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: "Coefficient of Determination (R²)", val: `${test_metrics.r2}%`, sub: "Variance explained", color: "text-emerald-400" },
            { label: "Root Mean Squared Error (RMSE)", val: `${test_metrics.rmse} t/ha`, sub: "Heavy error penalty", color: "text-cyan-400" },
            { label: "Mean Absolute Error (MAE)", val: `${test_metrics.mae} t/ha`, sub: "Average yield deviation", color: "text-amber-400" },
            { label: "Mean Absolute Pct Error (MAPE)", val: `${global_metrics.mape}%`, sub: "Average error bounds", color: "text-teal-400" }
          ].map((card, idx) => (
            <div key={idx} className="glass-panel p-4 flex flex-col justify-between">
              <span className="text-xs text-slate-400 block uppercase tracking-wider font-semibold">{card.label}</span>
              <span className={`text-xl sm:text-2xl font-bold font-mono ${card.color} block mt-2`}>{card.val}</span>
              <span className="text-xs text-slate-300 mt-1 font-semibold">{card.sub}</span>
            </div>
          ))}
        </section>

        {/* Baseline comparison */}
        <section className="glass-panel p-6">
          <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-2 flex items-center gap-2">
            <CheckCircle className="text-emerald-500 w-4 h-4" aria-hidden="true" /> Compared with simple predictors ({testStart}–{testEnd})
          </h3>
          <p className="text-xs text-slate-300 leading-relaxed mb-4">
            The model only adds value where it beats these. {bestBaseline && (test_metrics.rmse < bestBaseline.rmse - 0.001
              ? `It beats the best baseline (${bestBaseline.name.toLowerCase()}) by ${(bestBaseline.rmse - test_metrics.rmse).toFixed(3)} t/ha RMSE.`
              : `It does not beat the best baseline (${bestBaseline.name.toLowerCase()}).`)}
          </p>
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
                {[...baselines].sort((a, b) => a.rmse - b.rmse).map(b => (
                  <tr key={b.name} className={b.name === "CropPred model" ? "text-emerald-300 font-bold" : "text-slate-200"}>
                    <th scope="row" className="py-2 px-3 font-sans font-semibold">{b.name}</th>
                    <td className="py-2 px-3 text-right">{b.r2.toFixed(2)}</td>
                    <td className="py-2 px-3 text-right">{b.rmse.toFixed(4)}</td>
                    <td className="py-2 px-3 text-right">{b.mae.toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <dl className="grid grid-cols-2 md:grid-cols-5 gap-4 mt-5 text-xs">
            {Object.entries(model_metrics.test_r2_by_season || {}).map(([season, r2]) => (
              <div key={season} className="bg-[#0b0e14] border border-slate-800 p-3 rounded">
                <dt className="text-slate-400 uppercase tracking-wider">R² within {season}</dt>
                <dd className="text-white font-mono text-base mt-1">{r2}%</dd>
              </div>
            ))}
            <div className="bg-[#0b0e14] border border-slate-800 p-3 rounded">
              <dt className="text-slate-400 uppercase tracking-wider">Anomaly R²</dt>
              <dd className="text-white font-mono text-base mt-1">{model_metrics.test_anomaly_r2}%</dd>
              <dd className="text-slate-400 mt-1">skill on good and bad years (0 = none)</dd>
            </div>
            <div className="bg-[#0b0e14] border border-slate-800 p-3 rounded">
              <dt className="text-slate-400 uppercase tracking-wider">Weather weight</dt>
              <dd className="text-white font-mono text-base mt-1">{model_metrics.weather_weight}</dd>
              <dd className="text-slate-400 mt-1">chosen by cross-validation</dd>
            </div>
          </dl>
          {model_metrics.kalman && (
            <p className="text-xs text-slate-300 mt-4">
              Error-feedback correction (gain {model_metrics.kalman.gain}): CV RMSE {model_metrics.kalman.cv_rmse_with} with it vs {model_metrics.kalman.cv_rmse_without} without, so it is {model_metrics.kalman.applied ? "applied" : "not applied"}.
            </p>
          )}
        </section>

        <ProductionAndFactors production={model_metrics.production} />

        <HistoricalEvaluation />

        {/* Main Charts Row */}
        <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Chart 1: Actual vs Predicted */}
          <div className="glass-panel p-6">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-2 flex items-center gap-2">
              <TrendingUp className="text-emerald-500 w-4 h-4" aria-hidden="true" /> 1. Actual vs. predicted yield (test years)
            </h3>
            <p className="text-xs text-slate-400 leading-relaxed mb-4">
              Observed yields against held-out predictions. The three clusters are the three seasons, which is why pooled R² is high.
            </p>
            <div style={{ width: "100%", height: "300px" }}>
              <ResponsiveContainer>
                <ScatterChart margin={{ top: 10, right: 10, bottom: 10, left: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(38, 55, 83, 0.15)" />
                  <XAxis type="number" dataKey="actual" name="Actual Yield" unit=" t/ha" domain={[1.0, 5.5]} stroke="#94a3b8" tick={{ fontSize: 10 }} />
                  <YAxis type="number" dataKey="predicted" name="Predicted Yield" unit=" t/ha" domain={[1.0, 5.5]} stroke="#94a3b8" tick={{ fontSize: 10 }} />
                  <Tooltip 
                    cursor={{ strokeDasharray: '3 3' }} 
                    contentStyle={{ backgroundColor: "#090d16", borderColor: "rgba(38, 55, 83, 0.5)", color: "#f1f5f9", fontSize: "11px" }}
                  />
                  <Scatter name="Test Records" data={scatter_points} fill="#10b981" opacity={0.7} />
                  <ReferenceLine segment={[{ x: 1.0, y: 1.0 }, { x: 5.5, y: 5.5 }]} stroke="rgba(255, 255, 255, 0.3)" strokeWidth={1.5} strokeDasharray="3 3" label={{ value: "Y=X (Ideal)", fill: "rgba(255,255,255,0.4)", position: "top", fontSize: 9 }} />
                </ScatterChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Chart 2: Residual Normality Distribution */}
          <div className="glass-panel p-6">
            <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-2 flex items-center gap-2">
              <BarChart2 className="text-cyan-500 w-4 h-4" /> 2. Error Residuals Distribution
            </h3>
            <p className="text-xs text-slate-400 leading-relaxed mb-4">
              Histogram of errors (observed minus predicted). A peak away from 0 means the model is biased in the test years.
            </p>
            <div style={{ width: "100%", height: "300px" }}>
              <ResponsiveContainer>
                <BarChart data={residual_distribution} margin={{ top: 10, right: 10, bottom: 10, left: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(38, 55, 83, 0.15)" />
                  <XAxis dataKey="bin" name="Error bin" unit=" t/ha" stroke="#94a3b8" tick={{ fontSize: 10 }} />
                  <YAxis stroke="#94a3b8" tick={{ fontSize: 10 }} label={{ value: 'Frequency Count', angle: -90, position: 'insideLeft', style: { fill: '#64748b', fontSize: 10 } }} />
                  <Tooltip contentStyle={{ backgroundColor: "#090d16", borderColor: "rgba(38, 55, 83, 0.5)", color: "#f1f5f9", fontSize: "11px" }} />
                  <Bar dataKey="count" name="Frequency" fill="#06b6d4" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </section>

        {/* Third Row: District Rank & Chronological CV History */}
        <section className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          
          {/* Chart 3: District MAE Rank (Span 2) */}
          <div className="lg:col-span-2 glass-panel p-6 flex flex-col justify-between">
            <div>
              <div className="flex justify-between items-center mb-2">
                <h3 className="text-sm font-bold text-white uppercase tracking-wider flex items-center gap-2">
                  <Compass className="text-amber-500 w-4 h-4" /> 3. Regional Error Rankings (District MAE)
                </h3>
                
                {/* Switch view buttons */}
                <div className="flex gap-2">
                  <button 
                    onClick={() => setDistrictView("best")}
                    className={`px-2.5 py-1 text-[10px] font-bold rounded transition-all border ${districtView === "best" ? "bg-amber-500/10 text-amber-400 border-amber-500/40" : "bg-transparent text-slate-500 border-slate-900"}`}
                  >
                    Lowest Error
                  </button>
                  <button 
                    onClick={() => setDistrictView("worst")}
                    className={`px-2.5 py-1 text-[10px] font-bold rounded transition-all border ${districtView === "worst" ? "bg-amber-500/10 text-amber-400 border-amber-500/40" : "bg-transparent text-slate-500 border-slate-900"}`}
                  >
                    Highest Error
                  </button>
                </div>
              </div>
              <p className="text-xs text-slate-400 leading-relaxed mb-4">
                Average absolute test error per district.
              </p>
            </div>

            <div style={{ width: "100%", height: "280px" }}>
              <ResponsiveContainer>
                <BarChart data={rankedDistricts} layout="vertical" margin={{ top: 5, right: 10, left: 10, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(38, 55, 83, 0.15)" />
                  <XAxis type="number" stroke="#94a3b8" tick={{ fontSize: 10 }} />
                  <YAxis dataKey="district" type="category" stroke="#94a3b8" tick={{ fontSize: 10 }} width={80} />
                  <Tooltip contentStyle={{ backgroundColor: "#090d16", borderColor: "rgba(38, 55, 83, 0.5)", color: "#f1f5f9", fontSize: "11px" }} />
                  <Bar dataKey="mae" name="MAE (t/ha)" fill="#f59e0b" radius={[0, 4, 4, 0]}>
                    {rankedDistricts.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={districtView === "best" ? "#047857" : "#b91c1c"} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Table: Chronological Validation History */}
          <div className="glass-panel p-6 flex flex-col justify-between">
            <div>
              <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-2 flex items-center gap-2">
                <Layers className="text-teal-500 w-4 h-4" /> 4. Validation History
              </h3>
              <p className="text-xs text-slate-400 leading-relaxed mb-4">
                Rolling cross-validation: each fold trains on all earlier years and predicts the next one.
              </p>
            </div>

            <div className="space-y-3">
              {cv_folds.map((fold, idx) => (
                <div key={idx} className="bg-[#0b0e14] border border-slate-900 p-3 rounded">
                  <div className="flex justify-between items-center text-xs font-semibold text-white">
                    <span>{fold.fold}</span>
                    <span className="text-emerald-400 font-mono">R²: {fold.r2}%</span>
                  </div>
                  <div className="flex justify-between text-xs text-slate-400 font-mono mt-1">
                    <span>RMSE: {fold.rmse} t/ha</span>
                    <span>MAE: {fold.mae} t/ha</span>
                  </div>
                </div>
              ))}
              <div className="bg-[#0f1b2b] border border-slate-800 p-3 rounded text-center mt-2">
                <span className="text-slate-400 text-xs block font-bold">Mean Validation R²</span>
                <span className="text-emerald-400 font-mono font-bold text-base block mt-0.5">{model_metrics.cv.mean_r2}%</span>
              </div>
            </div>
          </div>
        </section>

        {/* Metric Formula Glossary (Academic Focus) */}
        <section className="glass-panel p-6">
          <h3 className="text-sm font-bold text-white uppercase tracking-wider mb-4 flex items-center gap-2">
            <HelpCircle className="text-slate-400 w-4.5 h-4.5" /> Performance Evaluation Formula Glossary
          </h3>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-xs text-slate-300">
            <div className="bg-[#090d16]/80 p-4 rounded-xl border border-slate-900 leading-relaxed">
              <span className="text-sm font-bold text-white block mb-1">1. Coefficient of Determination (R²)</span>
              <p className="text-slate-400">
                Share of the variance in yield explained, compared with always predicting the overall mean. Pooled across seasons it is dominated by the gap between Boro and Aus, so read it next to the baselines above.
              </p>
              <div className="bg-[#05080f] text-emerald-400 font-mono p-2.5 rounded text-center my-3 border border-slate-900">
                {"R² = 1 - ( Sum( (y_i - y_pred_i)² ) / Sum( (y_i - y_mean)² ) )"}
              </div>
            </div>

            <div className="bg-[#090d16]/80 p-4 rounded-xl border border-slate-900 leading-relaxed">
              <span className="text-sm font-bold text-white block mb-1">2. Root Mean Squared Error (RMSE)</span>
              <p className="text-slate-400">
                Represents the typical prediction deviation. Squaring the deviations before averaging penalizes larger prediction errors more heavily, reflecting high sensitivity to severe anomalies.
              </p>
              <div className="bg-[#05080f] text-cyan-400 font-mono p-2.5 rounded text-center my-3 border border-slate-900">
                {"RMSE = Sqrt( Mean( (y_i - y_pred_i)² ) )"}
              </div>
            </div>

            <div className="bg-[#090d16]/80 p-4 rounded-xl border border-slate-900 leading-relaxed">
              <span className="text-sm font-bold text-white block mb-1">3. Mean Absolute Error (MAE)</span>
              <p className="text-slate-400">
                Computes the average magnitude of absolute differences. Unlike RMSE, it treats all local deviation scales uniformly without compounding extreme outliers.
              </p>
              <div className="bg-[#05080f] text-amber-400 font-mono p-2.5 rounded text-center my-3 border border-slate-900">
                {"MAE = Mean( |y_i - y_pred_i| )"}
              </div>
            </div>

            <div className="bg-[#090d16]/80 p-4 rounded-xl border border-slate-900 leading-relaxed">
              <span className="text-sm font-bold text-white block mb-1">4. Mean Absolute Percentage Error (MAPE)</span>
              <p className="text-slate-400">
                Expresses prediction deviations as relative percentages. Normalizes the scale differences between low-yield (Aus) and high-yield (Boro) seasons.
              </p>
              <div className="bg-[#05080f] text-teal-400 font-mono p-2.5 rounded text-center my-3 border border-slate-900">
                {"MAPE = Mean( |(y_i - y_pred_i) / y_i| ) * 100%"}
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-900 bg-[#070a0f] py-6 text-center text-xs text-slate-400">
        © {new Date().getFullYear()} CropPred. Developed by tahmidxp96 | Made with Antigravity.
      </footer>
    </div>
  );
}
