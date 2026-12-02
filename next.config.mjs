/** @type {import('next').NextConfig} */
const isDev = process.env.NODE_ENV === 'development';
const basePath = isDev ? '' : '/CropPred';
// Changes on every deploy so browsers fetch the new data files (see app/lib/data.js).
const buildId = (process.env.GITHUB_SHA || Date.now().toString(36)).slice(0, 10);

const nextConfig = {
  output: 'export',
  trailingSlash: true,
  basePath: basePath,
  env: {
    NEXT_PUBLIC_BASE_PATH: basePath,
    NEXT_PUBLIC_BUILD_ID: buildId,
  },
  allowedDevOrigins: ["localhost:3000"],
};

export default nextConfig;
