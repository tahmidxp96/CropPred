"use client";

import React, { useState, useEffect, useMemo } from "react";
import Link from "next/link";
import {
  ComposedChart, Line, Area, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
  BarChart, Bar,
} from "recharts";
import {
  Activity, MapPin, Calendar, CloudRain, Sun, Thermometer, Droplets,
  AlertTriangle, ShieldCheck, Database, Info, Layers, RefreshCw, Cpu, Wind,
} from "lucide-react";
import DistrictMap from "./components/DistrictMap";
import { fetchData, KIND_LABELS } from "./lib/data";

const FEATURE_LABELS = {
  season_temp_c_anom: "Temperature",
  season_rain_mm_anom: "Rainfall",
  season_rh_pct_anom: "Humidity",
  season_solar_irradiance_anom: "Solar radiation",
  season_gdd_anom: "Growing degree days",
  season_dtr_anom: "Day-night range",
  season_soil_wetness_anom: "Surface soil wetness",
  season_soil_wetness_root_anom: "Root-zone soil wetness",
  season_specific_humidity_anom: "Specific humidity",
  season_et_anom: "Evapotranspiration",
  season_pet_anom: "Potential ET",
  flood_index: "Flood index",
  drought_index: "Drought index",
};

export default function Dashboard() {
  const [shapes, setShapes] = useState(null);
  const [districts, setDistricts] = useState([]);
  const [yieldData, setYieldData] = useState([]);
  const [summary, setSummary] = useState(null);

  const [selectedDistrict, setSelectedDistrict] = useState("Naogaon");
  const [selectedSeason, setSelectedSeason] = useState("Boro");
  const [selectedYear, setSelectedYear] = useState(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([
      fetchData("districts.json"),
      fetchData("yield_data.json"),
      fetchData("summary.json"),
      fetchData("district_shapes.json"),
    ])
      .then(([d, y, s, g]) => {
        setDistricts(d);
        setYieldData(y);
        setSummary(s);
        setShapes(g);
        setSelectedYear(s.last_observed_year + 1);
        setLoading(false);
      })
      .catch((err) => {
        console.error(err);
        setError(err.message);
        setLoading(false);
      });
  }, []);

  const years = useMemo(() => [...new Set(yieldData.map((r) => r.year))].sort((a, b) => a - b), [yieldData]);

  const seasonYear = useMemo(
    () => yieldData.filter((r) => r.season === selectedSeason && r.year === selectedYear),
    [yieldData, selectedSeason, selectedYear]
  );
  const mapValues = useMemo(() => Object.fromEntries(seasonYear.map((r) => [r.district, r.pred_yield_mtha])), [seasonYear]);
  // One colour range per season across all years, so the map is comparable between years.
  const mapDomain = useMemo(() => {
    const vals = yieldData.filter((r) => r.season === selectedSeason).map((r) => r.pred_yield_mtha).sort((a, b) => a - b);
    if (!vals.length) return [0, 1];
    return [vals[Math.floor(vals.length * 0.02)], vals[Math.floor(vals.length * 0.98)]];
  }, [yieldData, selectedSeason]);

  const series = useMemo(
    () =>
      yieldData
        .filter((r) => r.district === selectedDistrict && r.season === selectedSeason)
        .sort((a, b) => a.year - b.year)
        .map((r) => ({ ...r, band: r.pred_low != null ? [r.pred_low, r.pred_high] : null })),
    [yieldData, selectedDistrict, selectedSeason]
  );

  if (loading) {
    return (
      <div className="min-h-screen flex flex-col justify-center items-center bg-[#070a0f] text-slate-200" role="status">
        <RefreshCw className="animate-spin text-emerald-500 w-12 h-12 mb-4" aria-hidden="true" />
        <p className="text-lg font-medium tracking-wide">Loading yield data…</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex flex-col justify-center items-center bg-[#070a0f] text-slate-200 p-6 text-center" role="alert">
        <AlertTriangle className="text-rose-500 w-16 h-16 mb-4" aria-hidden="true" />
        <h1 className="text-2xl font-bold mb-2">The data could not be loaded</h1>
        <p className="text-rose-400 max-w-md">{error}</p>
        <p className="text-sm text-slate-400 mt-4">Run <code>make pipeline</code> to export the files to public/data/.</p>
      </div>
    );
  }

  const record = series.find((r) => r.year === selectedYear);
  const observedSeries = series.filter((r) => r.observed);
  const historicalAvg = observedSeries.length
    ? observedSeries.reduce((acc, r) => acc + r.yield_mtha, 0) / observedSeries.length
    : null;
  const deviation = record && historicalAvg ? ((record.pred_yield_mtha - historicalAvg) / historicalAvg) * 100 : 0;
  const lastObserved = summary.last_observed_year;
  const yieldsSimulated = summary.data_sources?.yields === "simulated";
  const weatherWeight = summary.weather_weight ?? summary.model_metrics?.weather_weight;

  const importanceData = Object.entries(summary.feature_importances || {})
    .filter(([k]) => FEATURE_LABELS[k])
    .map(([k, v]) => ({ name: FEATURE_LABELS[k], val: Math.round(v * 1000) / 10 }))
    .sort((a, b) => b.val - a.val)
    .slice(0, 8);

  const coords = districts.find((d) => d.name === selectedDistrict);

  return (
    <div className="min-h-screen bg-[#070a0f] text-slate-200 flex flex-col">
      <header className="border-b border-[rgba(38,55,83,0.4)] bg-[rgba(13,20,32,0.9)] sticky top-0 z-50 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 py-4 sm:px-6 lg:px-8 flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <div className="flex items-center gap-2">
              <Cpu className="text-emerald-500 w-6 h-6" aria-hidden="true" />
              <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-white glow-text">CropPred</h1>
            </div>
            <p className="text-xs sm:text-sm text-slate-300 mt-0.5">District rice yield estimates and forecasts for Bangladesh</p>
          </div>
          <nav className="flex flex-wrap items-center gap-3" aria-label="Main">
            <Link href="/performance" className="bg-[#0f1b2b] border border-slate-700 hover:border-slate-500 text-slate-100 font-bold text-xs px-3.5 py-1.5 rounded-lg flex items-center gap-1.5">
              <Activity className="w-3.5 h-3.5 text-emerald-400" aria-hidden="true" /> Performance
            </Link>
            <Link href="/methodology" className="bg-[#0f1b2b] border border-slate-700 hover:border-slate-500 text-slate-100 font-bold text-xs px-3.5 py-1.5 rounded-lg flex items-center gap-1.5">
              <Cpu className="w-3.5 h-3.5 text-emerald-400" aria-hidden="true" /> Methodology
            </Link>
            <Link href="/explorer" className="bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs px-3.5 py-1.5 rounded-lg flex items-center gap-1.5">
              <Database className="w-3.5 h-3.5" aria-hidden="true" /> Data explorer
            </Link>
            <div className="text-xs bg-slate-800/60 border border-slate-700/50 px-3 py-1.5 rounded text-slate-200 font-mono">
              Test R²: <span className="text-emerald-400 font-bold">{summary.model_metrics?.test?.r2 ?? "—"}%</span>
              <span className="text-slate-400"> (trend only: {summary.model_metrics?.baselines?.find((b) => b.name.startsWith("Trend"))?.r2 ?? "—"}%)</span>
            </div>
          </nav>
        </div>
      </header>

      <main className="flex-grow max-w-7xl w-full mx-auto px-4 py-6 sm:px-6 lg:px-8 flex flex-col gap-6">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Controls and map */}
          <section className="lg:col-span-4 flex flex-col gap-6" aria-label="Selection">
            <div className="glass-panel p-6 flex flex-col gap-5">
              <h2 className="text-lg font-semibold flex items-center gap-2 text-white border-b border-slate-800 pb-3">
                <Layers className="text-emerald-500 w-5 h-5" aria-hidden="true" /> Choose a district, season and year
              </h2>

              <div>
                <label htmlFor="district" className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                  <MapPin className="w-3.5 h-3.5 text-emerald-500" aria-hidden="true" /> District
                </label>
                <select
                  id="district"
                  value={selectedDistrict}
                  onChange={(e) => setSelectedDistrict(e.target.value)}
                  className="w-full bg-[#0d1420]/80 border border-slate-700 rounded px-3 py-2 text-sm text-slate-100 focus:outline-none focus:border-emerald-500"
                >
                  {districts.map((d) => (
                    <option key={d.name} value={d.name}>{d.name} ({d.division})</option>
                  ))}
                </select>
              </div>

              <fieldset>
                <legend className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                  <Activity className="w-3.5 h-3.5 text-cyan-500" aria-hidden="true" /> Season
                </legend>
                <div className="grid grid-cols-3 gap-2">
                  {["Aus", "Aman", "Boro"].map((season) => (
                    <button
                      key={season}
                      onClick={() => setSelectedSeason(season)}
                      aria-pressed={selectedSeason === season}
                      className={`py-1.5 text-xs font-medium rounded border ${
                        selectedSeason === season
                          ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/50"
                          : "bg-[#0d1420]/50 text-slate-300 border-slate-700 hover:border-slate-500"
                      }`}
                    >
                      {season}
                    </button>
                  ))}
                </div>
              </fieldset>

              <fieldset>
                <legend className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                  <Calendar className="w-3.5 h-3.5 text-amber-500" aria-hidden="true" /> Harvest year
                </legend>
                <div className="grid grid-cols-5 gap-1.5">
                  {years.map((yr) => (
                    <button
                      key={yr}
                      onClick={() => setSelectedYear(yr)}
                      aria-pressed={selectedYear === yr}
                      className={`py-1 rounded text-xs font-mono ${
                        selectedYear === yr
                          ? "bg-amber-500/20 text-amber-300 border border-amber-500/50"
                          : yr > lastObserved
                            ? "bg-[#0d1420]/50 text-cyan-300 border border-dashed border-slate-700 hover:border-slate-500"
                            : "bg-[#0d1420]/50 text-slate-300 border border-slate-700 hover:border-slate-500"
                      }`}
                    >
                      {yr}
                    </button>
                  ))}
                </div>
                {record?.pred_kind === "nowcast" && (
                  <p className="text-xs text-amber-200 mt-2 bg-amber-500/5 border border-amber-500/20 p-2 rounded">
                    {selectedYear}{" "}has real weather but no yield figure yet, so this is a nowcast from that weather. The
                    band shows the 10th to 90th percentile of the model&apos;s past errors.
                  </p>
                )}
                {record?.pred_kind === "forecast" && (
                  <p className="text-xs text-cyan-200 mt-2 bg-cyan-500/5 border border-cyan-500/20 p-2 rounded">
                    {selectedYear}{" "}is a scenario: the trend is extended and every past year&apos;s weather is tried in
                    turn. The value is the median and the band the 10th to 90th percentile; it widens with each year ahead.
                  </p>
                )}
              </fieldset>
            </div>

            <div className="glass-panel p-4">
              <h2 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-3">Predicted yield by district</h2>
              <DistrictMap
                shapes={shapes}
                values={mapValues}
                domain={mapDomain}
                selected={selectedDistrict}
                onSelect={setSelectedDistrict}
                caption={`${selectedSeason} ${selectedYear}. Click or press Enter on a district to select it.`}
              />
            </div>
          </section>

          {/* District detail */}
          <section className="lg:col-span-8 flex flex-col gap-6" aria-label="District detail">
            {record && (
              <div className="glass-panel p-6 flex flex-col gap-6">
                <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center border-b border-slate-800 pb-4 gap-2">
                  <div>
                    <h2 className="text-2xl font-bold text-white flex items-center gap-2">
                      {selectedDistrict}
                      <span className="text-sm font-normal text-slate-300">({record.division} division)</span>
                    </h2>
                    {coords && (
                      <p className="text-xs text-slate-400 mt-0.5 font-mono">{coords.lat.toFixed(3)}°N, {coords.lon.toFixed(3)}°E · {selectedSeason} {selectedYear}</p>
                    )}
                  </div>
                  <span className="bg-slate-800/60 text-slate-200 border border-slate-700 px-3 py-1 rounded text-xs">
                    {KIND_LABELS[record.pred_kind]}
                  </span>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div className="bg-[#090d16] border border-slate-800 rounded-xl p-4 flex flex-col justify-between">
                    <div>
                      <span className="text-xs uppercase tracking-wider text-slate-300 font-semibold block">Predicted yield</span>
                      <span className="text-3xl font-extrabold text-white mt-1 block">
                        {record.pred_yield_mtha.toFixed(2)} <span className="text-sm font-medium text-slate-300">t/ha</span>
                      </span>
                      {record.pred_low != null && (
                        <span className="text-xs text-slate-300 font-mono">80% range {record.pred_low.toFixed(2)}–{record.pred_high.toFixed(2)}</span>
                      )}
                    </div>
                    <div className="mt-3 pt-2 border-t border-slate-800 flex flex-col gap-1.5 text-xs text-slate-300 font-mono">
                      <div className="flex justify-between"><span>Base</span><span className="text-slate-100">{record.trend_yield_mtha.toFixed(2)}</span></div>
                      <div className="flex justify-between"><span>Weather effect</span><span className="text-slate-100">{record.weather_effect >= 0 ? "+" : ""}{record.weather_effect.toFixed(2)}</span></div>
                      {historicalAvg && (
                        <div className="flex justify-between">
                          <span>vs {observedSeries[0].year}–{lastObserved} average</span>
                          <span className={deviation >= 0 ? "text-emerald-300" : "text-rose-300"}>{deviation >= 0 ? "+" : ""}{deviation.toFixed(1)}%</span>
                        </div>
                      )}
                    </div>
                  </div>

                  <div className="bg-[#090d16] border border-slate-800 rounded-xl p-4 flex flex-col justify-between">
                    <div>
                      <span className="text-xs uppercase tracking-wider text-slate-300 font-semibold block">Observed yield</span>
                      <span className="text-3xl font-extrabold text-white mt-1 block">
                        {record.observed ? (
                          <>{record.yield_mtha.toFixed(2)} <span className="text-sm font-medium text-slate-300">t/ha</span></>
                        ) : (
                          <span className="text-amber-300 text-lg font-semibold italic">Not yet available</span>
                        )}
                      </span>
                    </div>
                    <div className="mt-3 pt-2 border-t border-slate-800 text-xs text-slate-300">
                      Source: {yieldsSimulated ? "simulated (not BBS data)" : "BBS Yearbook of Agricultural Statistics"}
                    </div>
                  </div>

                  <div className="bg-[#090d16] border border-slate-800 rounded-xl p-4 flex flex-col justify-between">
                    <div>
                      <span className="text-xs uppercase tracking-wider text-slate-300 font-semibold block">Production</span>
                      <span className="text-3xl font-extrabold text-white mt-1 block">
                        {record.observed && record.production_mt != null ? (
                          <>{Math.round(record.production_mt).toLocaleString()} <span className="text-sm font-medium text-slate-300">t</span></>
                        ) : record.pred_production_mt != null ? (
                          <>{Math.round(record.pred_production_mt).toLocaleString()} <span className="text-sm font-medium text-slate-300">t (forecast)</span></>
                        ) : (
                          <span className="text-amber-300 text-lg font-semibold italic">Not available</span>
                        )}
                      </span>
                      {!record.observed && record.prod_low != null && (
                        <span className="text-xs text-slate-400">
                          {Math.round(record.prod_low).toLocaleString()} to {Math.round(record.prod_high).toLocaleString()} t (10–90%)
                        </span>
                      )}
                      {record.observed && record.pred_production_mt != null && (
                        <span className="text-xs text-slate-400">model: {Math.round(record.pred_production_mt).toLocaleString()} t</span>
                      )}
                    </div>
                    <div className="mt-3 flex justify-between pt-2 border-t border-slate-800 text-xs text-slate-300 font-mono">
                      <span>{record.observed ? "Rice area" : "Area (last observed year)"}</span>
                      <span className="text-slate-100 font-bold">{Math.round(record.area_ha).toLocaleString()} ha</span>
                    </div>
                  </div>
                </div>

                <dl className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-4 bg-[#090d16]/40 p-4 rounded-xl border border-slate-800">
                  {[
                    [Thermometer, "Mean temp", `${record.temp_c}°C`, "text-amber-400"],
                    [Thermometer, "Skin temp", `${record.earth_skin_temp}°C`, "text-rose-400"],
                    [CloudRain, "Rainfall", `${record.rain_mm.toFixed(0)} mm`, "text-cyan-400"],
                    [Wind, "Wind", `${record.wind_speed.toFixed(1)} m/s`, "text-emerald-400"],
                    [Droplets, "Humidity", `${record.rh_pct.toFixed(0)}%`, "text-blue-400"],
                    [Sun, "PAR", `${record.solar_mj.toFixed(1)} MJ/m²/d`, "text-yellow-400"],
                  ].map(([Icon, label, value, color]) => (
                    <div key={label} className="flex items-center gap-3">
                      <Icon className={`w-5 h-5 ${color}`} aria-hidden="true" />
                      <div>
                        <dt className="text-xs uppercase text-slate-300 font-semibold">{label}</dt>
                        <dd className="text-sm font-bold text-slate-100">{value}</dd>
                      </div>
                    </div>
                  ))}
                </dl>
                {record.pred_kind === "forecast" && (
                  <p className="text-xs text-slate-400 -mt-3">Weather values for scenario years are medians over all past weather years.</p>
                )}

                <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4 p-4 bg-[#090d16]/30 border border-slate-800 rounded-xl">
                  <span className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Season stress indices</span>
                  <div className="flex flex-wrap gap-4 text-xs">
                    {[["Monsoon flooding", record.flood, "text-rose-300 bg-rose-500/10 border-rose-500/30"],
                      ["Dry-season drought", record.drought, "text-amber-300 bg-amber-500/10 border-amber-500/30"]].map(([label, v, cls]) => (
                      <div key={label} className="flex items-center gap-2">
                        <span className="text-slate-300">{label}:</span>
                        {v > 0 ? (
                          <span className={`flex items-center gap-1 border px-2.5 py-1 rounded ${cls}`}>
                            <AlertTriangle className="w-3.5 h-3.5" aria-hidden="true" /> Above threshold ({v.toFixed(1)})
                          </span>
                        ) : (
                          <span className="flex items-center gap-1 text-emerald-300 bg-emerald-500/10 border border-emerald-500/30 px-2.5 py-1 rounded">
                            <ShieldCheck className="w-3.5 h-3.5" aria-hidden="true" /> Below threshold
                          </span>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="glass-panel p-6 flex flex-col">
                <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-1">Yield over time (t/ha)</h3>
                <p className="text-xs text-slate-400 mb-3">Shaded band: 80% range for years without an observed yield.</p>
                <div style={{ width: "100%", height: "260px" }}>
                  <ResponsiveContainer>
                    <ComposedChart data={series} margin={{ top: 5, right: 5, left: -25, bottom: 5 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(38, 55, 83, 0.25)" />
                      <XAxis dataKey="year" stroke="#94a3b8" tick={{ fontSize: 10, fontFamily: "monospace" }} />
                      <YAxis stroke="#94a3b8" tick={{ fontSize: 10, fontFamily: "monospace" }} domain={["auto", "auto"]} />
                      <Tooltip
                        contentStyle={{ backgroundColor: "#090d16", borderColor: "rgba(38, 55, 83, 0.5)", color: "#f1f5f9" }}
                        formatter={(v, name) => (Array.isArray(v) ? [`${v[0]}–${v[1]}`, name] : [v, name])}
                      />
                      <Legend wrapperStyle={{ fontSize: "10px" }} />
                      <Area name="80% range" dataKey="band" stroke="none" fill="#22d3ee" fillOpacity={0.18} isAnimationActive={false} />
                      <Line name="Observed" type="monotone" dataKey="yield_mtha" stroke="#f1f5f9" strokeWidth={2.5} dot={{ r: 3 }} connectNulls={false} />
                      <Line name="Predicted" type="monotone" dataKey="pred_yield_mtha" stroke="#10b981" strokeWidth={2} strokeDasharray="4 4" dot={{ r: 2.5 }} />
                    </ComposedChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="glass-panel p-6 flex flex-col">
                <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-1">What the weather adds</h3>
                {weatherWeight === 0 ? (
                  <div className="text-sm text-slate-300 leading-relaxed flex flex-col gap-3 mt-2">
                    <p>
                      Cross-validation gave the weather model a weight of <strong className="text-white">0</strong>: on the
                      current labels it did not improve on the base without weather, so the predictions shown are the base (a smoothed level of recent official yields plus the yearly gain).
                    </p>
                    {yieldsSimulated && (
                      <p className="text-amber-200">
                        That is expected: the simulated yields do not depend on weather at all. With real BBS yields the
                        same pipeline will learn and use a weather effect if one exists.
                      </p>
                    )}
                    <Link href="/performance" className="text-emerald-300 hover:text-emerald-200 text-xs font-semibold">See the comparison with baselines →</Link>
                  </div>
                ) : (
                  <>
                    <p className="text-xs text-slate-400 mb-3">Share of the weather model&apos;s splits (weight {weatherWeight}).</p>
                    <div style={{ width: "100%", height: "240px" }}>
                      <ResponsiveContainer>
                        <BarChart data={importanceData} layout="vertical" margin={{ top: 5, right: 5, left: 10, bottom: 5 }}>
                          <CartesianGrid strokeDasharray="3 3" stroke="rgba(38, 55, 83, 0.25)" />
                          <XAxis type="number" stroke="#94a3b8" tick={{ fontSize: 10, fontFamily: "monospace" }} unit="%" />
                          <YAxis dataKey="name" type="category" stroke="#94a3b8" tick={{ fontSize: 10 }} width={110} />
                          <Tooltip contentStyle={{ backgroundColor: "#090d16", borderColor: "rgba(38, 55, 83, 0.5)", color: "#f1f5f9" }} />
                          <Bar dataKey="val" name="Importance (%)" fill="#10b981" radius={[0, 4, 4, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </>
                )}
              </div>
            </div>
          </section>
        </div>

        <section className="glass-panel p-6 flex flex-col gap-4">
          <h2 className="text-xl font-bold text-white border-b border-slate-800 pb-3 flex items-center gap-2">
            <Database className="text-emerald-500 w-6 h-6" aria-hidden="true" /> Data sources
          </h2>
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
            <p className="text-sm text-slate-300">Every number on this site is computed from these inputs by the Python pipeline in the repository.</p>
            <Link href="/explorer" className="text-xs text-emerald-300 hover:text-emerald-200 font-bold bg-[#0d1420]/80 border border-slate-700 px-3 py-1.5 rounded">
              Browse the raw tables →
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-slate-700 text-slate-300 uppercase tracking-wider">
                  <th scope="col" className="py-3 px-4 font-semibold">Source</th>
                  <th scope="col" className="py-3 px-4 font-semibold">Variables</th>
                  <th scope="col" className="py-3 px-4 font-semibold">Coverage</th>
                  <th scope="col" className="py-3 px-4 font-semibold">Role</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800 text-slate-200">
                <tr>
                  <th scope="row" className="py-3.5 px-4 font-semibold text-white">
                    {yieldsSimulated ? "Simulated yields (src/fetch/simulate_bbs.py)" : "BBS Yearbook of Agricultural Statistics"}
                  </th>
                  <td className="py-3.5 px-4">Rice area (ha), production (t), yield (t/ha) for Aus, Aman, Boro</td>
                  <td className="py-3.5 px-4">64 districts, {summary.model_metrics?.observed_years?.join("–")}</td>
                  <td className={`py-3.5 px-4 ${yieldsSimulated ? "text-amber-300" : "text-emerald-300"}`}>
                    Labels{yieldsSimulated ? " (placeholder until real BBS data is imported)" : ""}
                  </td>
                </tr>
                <tr>
                  <th scope="row" className="py-3.5 px-4 font-semibold text-white">NASA POWER monthly API</th>
                  <td className="py-3.5 px-4">Temperature, rainfall, humidity, radiation, soil wetness, evapotranspiration, wind</td>
                  <td className="py-3.5 px-4">District centroids, monthly</td>
                  <td className="py-3.5 px-4 text-cyan-300">Seasonal weather anomalies</td>
                </tr>
                <tr>
                  <th scope="row" className="py-3.5 px-4 font-semibold text-white">FAOSTAT (national)</th>
                  <td className="py-3.5 px-4">National harvested area, production, yield</td>
                  <td className="py-3.5 px-4">Bangladesh, annual</td>
                  <td className="py-3.5 px-4 text-slate-300">Reference only: {summary.data_sources?.fao}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section className="glass-panel p-6 flex flex-col gap-4">
          <h2 className="text-xl font-bold text-white border-b border-slate-800 pb-3 flex items-center gap-2">
            <Info className="text-emerald-500 w-6 h-6" aria-hidden="true" /> Limitations
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 text-xs text-slate-300 leading-relaxed">
            {[
              ["Simulated labels", yieldsSimulated
                ? "Until real BBS district yields are imported, the yields are generated by a formula, so no accuracy number here measures real-world skill."
                : "District yields come from BBS yearbooks and inherit their revisions and reporting lags."],
              ["End-of-season estimate", "Each season's prediction uses that season's full weather, so it is available after harvest, not before planting."],
              ["Scenario years", "From the first year without weather data, results are scenarios built from past weather, not weather forecasts."],
              ["What is not modelled", "Soil, salinity, irrigation, varieties, prices and single-day shocks such as flash floods or cyclones at harvest."],
            ].map(([title, text]) => (
              <div key={title} className="flex flex-col gap-2">
                <h3 className="font-semibold text-white text-sm flex items-center gap-1.5">
                  <AlertTriangle className="text-amber-500 w-4 h-4" aria-hidden="true" /> {title}
                </h3>
                <p>{text}</p>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-800 bg-[#06080c] py-6 mt-12 text-center text-xs text-slate-400">
        <p>© 2026 CropPred. Developed by tahmidxp96 | Made with Antigravity.</p>
        <p className="mt-1">Pipeline: Python | Front end: Next.js | Hosting: GitHub Pages</p>
      </footer>
    </div>
  );
}
