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

/** Sessão do núcleo (variáveis e funções), no formato de `exportar_sessao_json`. */
export function sessao(): string | null {
  return ler<string | null>("sessao", null);
}

export function salvarSessao(json: string): void {
  gravar("sessao", json);
}
