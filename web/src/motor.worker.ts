/// <reference lib="webworker" />
// Roda o Python (Pyodide + núcleo calceng) fora da thread da interface.
// Tudo é carregado dos arquivos do próprio app: nenhum acesso à internet.

import type { Pedido, Resposta } from "./tipos";

type AvaliarJson = (entrada: string, opcoes: string) => string;

let avaliarJson: AvaliarJson | undefined;

async function iniciar(base: string): Promise<string> {
  const indexURL = new URL("pyodide/", base).href;
  const { loadPyodide } = await import(/* @vite-ignore */ `${indexURL}pyodide.mjs`);
  const pyodide = await loadPyodide({ indexURL, packageBaseUrl: indexURL });
  await pyodide.loadPackage(["sympy", "numpy"], { messageCallback: () => {} });

  const resposta = await fetch(new URL("py/calceng.zip", base));
  if (!resposta.ok) throw new Error(`núcleo não encontrado (HTTP ${resposta.status})`);
  pyodide.unpackArchive(await resposta.arrayBuffer(), "zip", { extractDir: "/home/pyodide/app" });
  pyodide.runPython("import sys; sys.path.insert(0, '/home/pyodide/app')");

  const api = pyodide.pyimport("calceng.api");
  avaliarJson = api.avaliar_json as AvaliarJson;
  avaliarJson("1+1", "{}"); // aquece o SymPy: a primeira conta é a mais lenta
  return pyodide.runPython("import sys, calceng; f'calceng {calceng.__version__} · Python {sys.version.split()[0]}'");
}

self.onmessage = async (evento: MessageEvent<Pedido>) => {
  const pedido = evento.data;
  let resposta: Resposta;
  try {
    if (pedido.tipo === "iniciar") {
      resposta = { id: pedido.id, ok: true, valor: await iniciar(pedido.base) };
    } else {
      if (!avaliarJson) throw new Error("motor ainda não iniciado");
      const json = avaliarJson(pedido.entrada, JSON.stringify(pedido.opcoes));
      resposta = { id: pedido.id, ok: true, valor: JSON.parse(json) };
    }
  } catch (erro) {
    resposta = { id: pedido.id, ok: false, erro: erro instanceof Error ? erro.message : String(erro) };
  }
  self.postMessage(resposta);
};
