// Estado persistente da interface, guardado no próprio aparelho (localStorage).
// Nada sai do aparelho.

import type { ModoEntrada, Opcoes, Resultado, Vista } from "./tipos";

export interface Config {
  angulo: Opcoes["angulo"];
  formato: Opcoes["formato"];
  digitos: number;
  casas: number;
  complexo: Opcoes["complexo"];
  entrada: ModoEntrada;
  vista: Vista;
  teclado: boolean;
}

const PADRAO: Config = {
  angulo: "rad",
  formato: "padrao",
  digitos: 12,
  casas: 4,
  complexo: "ret",
  entrada: "alg",
  vista: "cas",
  teclado: window.matchMedia("(max-width: 720px)").matches,
};

const PREFIXO = "calceng.";
const MAX_HISTORICO = 200;

function ler<T>(chave: string, padrao: T): T {
  try {
    const texto = localStorage.getItem(PREFIXO + chave);
    return texto === null ? padrao : (JSON.parse(texto) as T);
  } catch {
    return padrao;
  }
}

function gravar(chave: string, valor: unknown): void {
  try {
    localStorage.setItem(PREFIXO + chave, JSON.stringify(valor));
  } catch {
    // armazenamento cheio ou bloqueado: o app continua funcionando sem salvar
  }
}

export const config: Config = { ...PADRAO, ...ler<Partial<Config>>("config", {}) };

export function salvarConfig(): void {
  gravar("config", config);
}

export function opcoes(): Opcoes {
  return {
    modo: config.vista,
    angulo: config.angulo,
    formato: config.formato,
    digitos: config.digitos,
    casas: config.casas,
    complexo: config.complexo,
  };
}

export function historico(vista: Vista): Resultado[] {
  return ler<Resultado[]>(`historico.${vista}`, []);
}

export function salvarHistorico(vista: Vista, itens: Resultado[]): void {
  gravar(`historico.${vista}`, itens.slice(-MAX_HISTORICO));
}

export function pilhaRpn(vista: Vista): Resultado[] {
  return ler<Resultado[]>(`rpn.${vista}`, []);
}

export function salvarPilhaRpn(vista: Vista, itens: Resultado[]): void {
  gravar(`rpn.${vista}`, itens);
}

/** Últimos valores digitados no Solve, por fórmula. */
export function valoresFormula(id: string): Record<string, string> {
  return ler<Record<string, Record<string, string>>>("formulas", {})[id] ?? {};
}

export function salvarValoresFormula(id: string, valores: Record<string, string>): void {
  const todos = ler<Record<string, Record<string, string>>>("formulas", {});
  todos[id] = valores;
  gravar("formulas", todos);
}

export function ultimaFormula(): string | null {
  return ler<string | null>("formula.ultima", null);
}

export function salvarUltimaFormula(id: string): void {
  gravar("formula.ultima", id);
}

/** Sessão do núcleo (variáveis e funções), no formato de `exportar_sessao_json`. */
export function sessao(): string | null {
  return ler<string | null>("sessao", null);
}

export function salvarSessao(json: string): void {
  gravar("sessao", json);
}

/** Traços, janela e sliders do painel de gráficos. */
export function estadoGrafico(): unknown {
  return ler<unknown>("grafico", {});
}

export function salvarEstadoGrafico(valor: unknown): void {
  gravar("grafico", valor);
}

/** Carta de Smith, arquivo Touchstone e amplificador do painel de micro-ondas. */
export function estadoRedes(): unknown {
  return ler<unknown>("redes", {});
}

export function salvarEstadoRedes(valor: unknown): void {
  gravar("redes", valor);
}

/** Dados e escolhas do painel de estatística. */
export function estadoEstatistica(): unknown {
  return ler<unknown>("estatistica", {});
}

export function salvarEstadoEstatistica(valor: unknown): void {
  gravar("estatistica", valor);
}

/** Valores e escolhas do painel de finanças. */
export function estadoFinancas(): unknown {
  return ler<unknown>("financas", {});
}

export function salvarEstadoFinancas(valor: unknown): void {
  gravar("financas", valor);
}

/** Células da planilha (texto digitado) e preferências. */
export function estadoPlanilha(): unknown {
  return ler<unknown>("planilha", {});
}

export function salvarEstadoPlanilha(valor: unknown): void {
  gravar("planilha", valor);
}

/** Construção da geometria dinâmica. */
export function estadoGeometria(): unknown {
  return ler<unknown>("geometria", {});
}

export function salvarEstadoGeometria(valor: unknown): void {
  gravar("geometria", valor);
}

/** Rascunho do editor de programas (o programa executado fica na sessão). */
export function estadoProgramas(): unknown {
  return ler<unknown>("programas", {});
}

export function salvarEstadoProgramas(valor: unknown): void {
  gravar("programas", valor);
}
