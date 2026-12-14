/// <reference lib="webworker" />
// Roda o Python (Pyodide + núcleo calceng) fora da thread da interface.
// Tudo é carregado dos arquivos do próprio app: nenhum acesso à internet.

import type { FuncaoApi, Pedido, Resposta } from "./tipos";

const PERMITIDAS: ReadonlySet<FuncaoApi> = new Set<FuncaoApi>([
  "avaliar_json",
  "avaliar_latex_json",
  "variaveis_json",
  "apagar_variavel",
  "exportar_sessao_json",
  "importar_sessao_json",
  "limpar_sessao",
  "catalogo_json",
  "formulas_json",
  "resolver_formula_json",
  "grafico_json",
  "tabela_json",
  "touchstone_json",
  "smith_json",
  "amplificador_json",
  "estatistica1_json",
  "estatistica2_json",
  "inferencia_json",
  "probabilidade_json",
  "tvm_json",
  "amortizacao_json",
  "fluxo_caixa_json",
  "taxas_json",
  "programa_executar_json",
  "programa_apagar_json",
  "programas_json",
  "planilha_json",
  "planilha_importar_json",
]);

let api: Record<FuncaoApi, (...args: string[]) => unknown> | undefined;

async function iniciar(base: string): Promise<string> {
  const indexURL = new URL("pyodide/", base).href;
  const { loadPyodide } = await import(/* @vite-ignore */ `${indexURL}pyodide.mjs`);
  const pyodide = await loadPyodide({ indexURL, packageBaseUrl: indexURL });
  await pyodide.loadPackage(["sympy", "numpy"], { messageCallback: () => {} });

  const resposta = await fetch(new URL("py/calceng.zip", base));
  if (!resposta.ok) throw new Error(`núcleo não encontrado (HTTP ${resposta.status})`);
  pyodide.unpackArchive(await resposta.arrayBuffer(), "zip", { extractDir: "/home/pyodide/app" });
  pyodide.runPython("import sys; sys.path.insert(0, '/home/pyodide/app')");

  const modulo = pyodide.pyimport("calceng.api");
  api = Object.fromEntries([...PERMITIDAS].map((nome) => [nome, modulo[nome]])) as typeof api;
  api!.avaliar_json("1+1", "{}"); // aquece o SymPy: a primeira conta é a mais lenta
  api!.limpar_sessao();
  return pyodide.runPython(
    "import sys, calceng; f'calceng {calceng.__version__} · Python {sys.version.split()[0]}'",
  );
}

self.onmessage = async (evento: MessageEvent<Pedido>) => {
  const pedido = evento.data;
  let resposta: Resposta;
  try {
    if (pedido.tipo === "iniciar") {
      resposta = { id: pedido.id, ok: true, valor: await iniciar(pedido.base) };
    } else {
      if (!api) throw new Error("motor ainda não iniciado");
      if (!PERMITIDAS.has(pedido.funcao)) throw new Error(`função não permitida: ${pedido.funcao}`);
      resposta = { id: pedido.id, ok: true, valor: api[pedido.funcao](...pedido.args) };
    }
  } catch (erro) {
    resposta = { id: pedido.id, ok: false, erro: erro instanceof Error ? erro.message : String(erro) };
  }
  self.postMessage(resposta);
};
