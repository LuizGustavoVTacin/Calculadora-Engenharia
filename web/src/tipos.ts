/** Tipos compartilhados entre a interface, o worker e o núcleo Python. */

export type Vista = "home" | "cas";
export type ModoEntrada = "alg" | "txt" | "rpn";

/** Espelha `calceng.motor.Opcoes`. */
export interface Opcoes {
  modo: Vista;
  angulo: "rad" | "deg";
  formato: "padrao" | "fixo" | "cientifico" | "engenharia";
  digitos: number;
  casas: number;
  complexo: "ret" | "polar";
}

/** Espelha `calceng.motor.Resultado`. */
export interface Resultado {
  ok: boolean;
  entrada: string;
  exato: string;
  aproximado: string;
  latex: string;
  latex_aproximado: string;
  erro: string;
  avisos: string[];
  definiu: string;
}

export interface Variavel {
  nome: string;
  parametros: string[];
  valor: string;
  latex: string;
  fonte: string;
}

export interface ItemCatalogo {
  nome: string;
  categoria: string;
  sintaxe: string;
  descricao: string;
  exemplo: string;
  formula: string;
  referencia: string;
}

/** Funções de `calceng.api` que a interface pode chamar. */
export type FuncaoApi =
  | "avaliar_json"
  | "avaliar_latex_json"
  | "variaveis_json"
  | "apagar_variavel"
  | "exportar_sessao_json"
  | "importar_sessao_json"
  | "limpar_sessao"
  | "catalogo_json";

export type Pedido =
  | { id: number; tipo: "iniciar"; base: string }
  | { id: number; tipo: "chamar"; funcao: FuncaoApi; args: string[] };

export type Resposta =
  | { id: number; ok: true; valor: unknown }
  | { id: number; ok: false; erro: string };
