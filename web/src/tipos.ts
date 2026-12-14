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

// ---------------------------------------------------------------- micro-ondas

type Falha = { ok: false; erro: string };

export interface ParametroS {
  re: Numeros;
  im: Numeros;
  db: Numeros;
  fase: Numeros;
}

export interface AnaliseRede {
  ok: true;
  portas: number;
  z0: number;
  pontos: number;
  f: number[];
  parametro: string;
  formato: string;
  versao: string;
  s: Record<string, ParametroS>;
  quadripolo?: { k: Numeros; mu: Numeros; delta: Numeros; gmax_db: Numeros; incondicional: boolean[] };
}

export interface InfoGama {
  gama: [number, number];
  modulo: number;
  angulo: number;
  z: [number, number] | null;
  vswr: number | null;
  rl_db: number | null;
}

export interface CirculoSmith {
  re: Numeros;
  im: Numeros;
}

export type ItemSmith = { id: string } & (
  | ({ ok: true; zl: [number, number] | null; circulo: CirculoSmith; tocos: { d: number; aberto: number; curto: number }[] } & InfoGama)
  | { ok: false; erro: string }
);

export type RespostaSmith = { ok: true; z0: number; itens: ItemSmith[] } | Falha;
export type RespostaTouchstone = AnaliseRede | Falha;

export type RespostaAmplificador =
  | {
      ok: true;
      delta: [number, number];
      delta_mod: number;
      k: number;
      mu: number;
      gmax_db: number;
      tipo_ganho: "MAG" | "MSG";
      incondicional: boolean;
      gtu_db: number | null;
      circulos: Partial<Record<"entrada" | "saida", { centro: [number, number]; raio: number; estavel_dentro: boolean; pontos: CirculoSmith }>>;
      gs?: InfoGama;
      gl?: InfoGama;
    }
  | Falha;

// ------------------------------------------------------------------ estatística (F6)

export interface LinhaResumo {
  rotulo: string;
  simbolo?: string;
  valor: number | string | null;
}

export type RespostaUmaVar =
  | {
      ok: true;
      n: number;
      resumo: LinhaResumo[];
      valores: number[];
      frequencias: number[] | null;
      caixa: {
        q1: number;
        mediana: number;
        q3: number;
        bigode_inf: number;
        bigode_sup: number;
        atipicos: number[];
      } | null;
      histograma: { bordas: number[]; contagens: number[]; largura: number };
    }
  | Falha;

export interface AjusteModelo {
  modelo: string;
  nome: string;
  forma: string;
  ok: boolean;
  erro?: string;
  r2?: number | null;
  texto?: string;
  latex?: string;
  completo?: string;
  curva?: { x: number[]; y: (number | null)[] };
  residuos?: number[];
}

export type RespostaDuasVar =
  | { ok: true; n: number; x: number[]; y: number[]; resumo: LinhaResumo[]; ajustes: AjusteModelo[]; modelo: string }
  | Falha;

export type RespostaInferencia =
  | {
      ok: true;
      tipo: "teste";
      rejeita: boolean;
      decisao: string;
      linhas: LinhaResumo[];
      grafico: {
        distribuicao: "normal" | "t" | "chi2";
        params: number[];
        x: number[];
        y: number[];
        estatistica: number;
        simbolo: string;
        criticos: number[];
        regioes: [number, number][];
      };
    }
  | { ok: true; tipo: "intervalo"; confianca: number; linhas: LinhaResumo[]; intervalo: [number, number, number] }
  | Falha;

export type RespostaProbabilidade =
  | {
      ok: true;
      discreta: boolean;
      probabilidade: number;
      x: number | null;
      curva?: { x: number[]; y: number[] };
      barras?: { k: number[]; p: number[] };
      regiao: [number, number];
    }
  | Falha;

// ------------------------------------------------------------------ finanças (F7)

export type VariavelTvm = "n" | "i" | "pv" | "pmt" | "fv";

export type RespostaTvm =
  | {
      ok: true;
      valores: Record<VariavelTvm, number>;
      resolvido: VariavelTvm;
      taxa_periodo: number;
      taxa_efetiva_anual: number;
      total_pagamentos: number;
      juros_totais: number;
      saldos: number[];
      fluxos: number[];
    }
  | Falha;

export type RespostaAmortizacao =
  | {
      ok: true;
      sistema: string;
      nome: string;
      linhas: [number, number, number, number, number][];
      totais: { prestacoes: number; juros: number; amortizacao: number };
    }
  | Falha;

export type RespostaFluxo =
  | {
      ok: true;
      n: number;
      fluxos: number[];
      taxa: number;
      vpl: number;
      tir: number[];
      tirm: number | null;
      payback: number | null;
      payback_descontado: number | null;
      il: number | null;
      perfil: { taxa: number[]; vpl: (number | null)[] };
      acumulado: number[];
      acumulado_descontado: number[];
      avisos: string[];
    }
  | Falha;

export type RespostaTaxas =
  | {
      ok: true;
      efetivas: { periodo: string; rotulo: string; taxa: number }[];
      outras: { rotulo: string; taxa: number }[];
    }
  | Falha;

// ------------------------------------------------------------------ planilha e programas (F8)

export interface CelulaCalculada {
  tipo: "numero" | "formula" | "texto";
  exato?: string;
  aproximado?: string;
  texto?: string;
  erro?: string;
}

export type RespostaPlanilha =
  | { ok: true; celulas: Record<string, CelulaCalculada>; exportado?: string }
  | Falha;

export type RespostaImportar = { ok: true; grade: string[][] } | Falha;

export interface FuncaoPrograma {
  nome: string;
  assinatura: string;
  doc: string;
}

export type RespostaPrograma =
  | { ok: true; saida: string; avisos: string[]; funcoes: FuncaoPrograma[] }
  | { ok: false; erro: string; saida?: string; funcoes?: FuncaoPrograma[] };

export type RespostaProgramas =
  | {
      ok: true;
      programas: { nome: string; codigo: string; funcoes: FuncaoPrograma[] }[];
      exemplos: Record<string, string>;
    }
  | Falha;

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
  | "tabela_json"
  | "touchstone_json"
  | "smith_json"
  | "amplificador_json"
  | "estatistica1_json"
  | "estatistica2_json"
  | "inferencia_json"
  | "probabilidade_json"
  | "tvm_json"
  | "amortizacao_json"
  | "fluxo_caixa_json"
  | "taxas_json"
  | "programa_executar_json"
  | "programa_apagar_json"
  | "programas_json"
  | "planilha_json"
  | "planilha_importar_json";

export type Pedido =
  | { id: number; tipo: "iniciar"; base: string }
  | { id: number; tipo: "chamar"; funcao: FuncaoApi; args: string[] };

export type Resposta =
  | { id: number; ok: true; valor: unknown }
  | { id: number; ok: false; erro: string };
