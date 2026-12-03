/** @type {import('next').NextConfig} */
// Exportación estática: la interfaz se empaqueta dentro de la app Tauri
// (escritorio y Android) y habla directamente con el servidor LangGraph.
const nextConfig = {
  output: "export",
  images: { unoptimized: true },
  trailingSlash: true,
};

export default nextConfig;
