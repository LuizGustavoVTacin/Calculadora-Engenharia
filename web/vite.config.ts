import { defineConfig } from "vite";
import { VitePWA } from "vite-plugin-pwa";

export default defineConfig({
  // Caminhos relativos: o mesmo build serve no GitHub Pages, no Tauri e no Capacitor.
  base: "./",
  worker: { format: "es" },
  // O Plotly (~4,6 MB) fica num pedaço à parte, carregado só ao abrir os gráficos.
  build: { target: "es2022", chunkSizeWarningLimit: 6000 },
  plugins: [
    VitePWA({
      registerType: "autoUpdate",
      injectRegister: false,
      manifest: {
        name: "Calculadora de Engenharia",
        short_name: "CalcEng",
        description: "Calculadora de engenharia offline: CAS, gráficos, estatística, finanças, planilha e geometria",
        lang: "pt-BR",
        display: "standalone",
        background_color: "#11151c",
        theme_color: "#11151c",
        icons: [{ src: "icone.svg", sizes: "any", type: "image/svg+xml", purpose: "any" }],
      },
      workbox: {
        // Pré-carrega TUDO (inclusive o Python) na instalação: depois disso, nada vem da rede.
        globPatterns: ["**/*.{html,js,mjs,css,wasm,whl,zip,json,woff2,svg,webmanifest}"],
        maximumFileSizeToCacheInBytes: 64 * 1024 * 1024,
        clientsClaim: true,
        skipWaiting: true,
        navigateFallback: "index.html",
      },
    }),
  ],
});
