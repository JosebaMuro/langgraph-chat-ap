// Empaqueta el agente en un único dist/agent.mjs para el APK (sin node_modules).
import { build } from "esbuild";

// @langchain/langgraph-api comprueba versiones leyendo su package.json con una
// ruta relativa al archivo, que no existe dentro del paquete único: se sustituye
// por una comprobación vacía (las versiones ya las fija package-lock.json).
const sinSemver = {
  name: "sin-semver",
  setup(b) {
    b.onLoad({ filter: /langgraph-api[\\/]dist[\\/]semver[\\/]index\.mjs$/ }, () => ({
      contents: "export async function checkSemver(){return []}\nexport async function checkLangGraphSemver(){return []}\n",
      loader: "js",
    }));
  },
};

await build({
  entryPoints: ["src/server.mjs"],
  bundle: true,
  platform: "node",
  format: "esm",
  target: "node22",
  outfile: "dist/agent.mjs",
  banner: { js: "import { createRequire } from 'module'; const require = createRequire(import.meta.url);" },
  plugins: [sinSemver],
  logLevel: "warning",
});
