import "./globals.css";
import SimulatedDataBanner from "./components/SimulatedDataBanner";

export const metadata = {
  title: "CropPred | Bangladesh district rice yield forecasts",
  description:
    "District-level rice yield estimates and scenario forecasts for Bangladesh from NASA POWER weather and a trend + weather-anomaly model. Yields: BBS Yearbook of Agricultural Statistics, 2010-2025.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet" />
      </head>
      <body>
        <SimulatedDataBanner />
        {children}
      </body>
    </html>
  );
}
