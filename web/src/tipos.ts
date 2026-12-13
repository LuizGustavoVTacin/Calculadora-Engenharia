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

export interface VariavelFormula {
  nome: string;
  descricao: string;
  unidade: string;
  latex: string;
}

/** Fórmula do Solve (espelha `calceng.formulas.lista_formulas`). */
export interface Formula {
  id: string;
  nome: string;
  categoria: string;
  equacao: string;
  latex: string;
  referencia: string;
  variaveis: VariavelFormula[];
}

export type RespostaSolve =
  | { ok: true; alvo: string; solucoes: { aproximado: string; latex: string; valor: string }[] }
  | { ok: false; erro: string };

export type TipoTraco = "funcao" | "parametrica" | "polar" | "sequencia" | "implicita";

/** Traço como o núcleo o recebe (`calceng.grafico.Traco`). */
export interface TracoPedido {
  id: string;
  tipo: TipoTraco;
  expr: string;
  expr2: string;
  iniciais: string;
  db: boolean;
}

export type Numeros = (number | null)[];

export interface Curva {
  x: Numeros;
  y: Numeros;
  t?: Numeros;
  r?: Numeros;
  theta?: Numeros;
}

export interface Grade {
  x: Numeros;
  y: Numeros;
  z: Numeros[];
  modo: "regiao" | "curva";
  relacao: "<" | "<=" | ">" | ">=" | "=";
}

export type TracoResposta = { id: string; tipo: TipoTraco } & (
  | { ok: true; curvas: Curva[]; grade?: Grade }
  | { ok: false; erro: string }
);

export type RespostaGrafico =
  | { ok: true; tracos: TracoResposta[]; parametros: string[]; y: [number, number] }
  | { ok: false; erro: string };

export type RespostaTabela =
  | {
      ok: true;
      variavel: Numeros;
      colunas: ({ nome: string; id: string } & ({ valores: Numeros } | { erro: string }))[];
      parametros: string[];
    }
  | { ok: false; erro: string };

/** Funções de `calceng.api` que a interface pode chamar. */
export type FuncaoApi =
  | "avaliar_json"
  | "avaliar_latex_json"
  | "variaveis_json"
  | "apagar_variavel"
  | "exportar_sessao_json"
  | "importar_sessao_json"
  | "limpar_sessao"
  | "catalogo_json"
  | "formulas_json"
  | "resolver_formula_json"
  | "grafico_json"
  | "tabela_json";

export type Pedido =
  | { id: number; tipo: "iniciar"; base: string }
  | { id: number; tipo: "chamar"; funcao: FuncaoApi; args: string[] };

export type Resposta =
  | { id: number; ok: true; valor: unknown }
  | { id: number; ok: false; erro: string };
