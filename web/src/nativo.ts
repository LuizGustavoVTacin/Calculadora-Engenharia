// Integração com os empacotamentos nativos: Capacitor (APK Android) e Tauri (Windows).
// No navegador, nada aqui faz efeito.

import { Capacitor } from "@capacitor/core";

/** Rodando dentro do APK (Capacitor) ou do app desktop (Tauri)? */
export function ehNativo(): boolean {
  return Capacitor.isNativePlatform() || "__TAURI_INTERNALS__" in window || location.hostname === "tauri.localhost";
}

/**
 * Botão "voltar" do Android: fecha o painel aberto (o de cima); sem painel, sai do app,
 * como os apps nativos.
 */
export async function configurarVoltar(): Promise<void> {
  if (!Capacitor.isNativePlatform()) return;
  const { App } = await import("@capacitor/app");
  await App.addListener("backButton", () => {
    const abertos = [...document.querySelectorAll<HTMLDialogElement>("dialog[open]")];
    const topo = abertos[abertos.length - 1];
    if (topo) topo.close();
    else void App.exitApp();
  });
}
