// Cliente do worker Python. Se um cálculo passar do tempo limite, o worker é
// descartado e recriado (e a sessão salva é restaurada), para a interface nunca travar.

import type {
  Formula,
  FuncaoApi,
  ItemCatalogo,
  Opcoes,
  Pedido,
  Resposta,
  RespostaAmortizacao,
  RespostaAmplificador,
  RespostaDuasVar,
  RespostaFluxo,
  RespostaGrafico,
  RespostaImportar,
  RespostaInferencia,
  RespostaPlanilha,
  RespostaProbabilidade,
  RespostaPrograma,
  RespostaProgramas,
  RespostaSmith,
  RespostaSolve,
  RespostaTaxas,
  RespostaTabela,
  RespostaTouchstone,
  RespostaTvm,
  RespostaUmaVar,
  Resultado,
  Variavel,
} from "./tipos";

type Pendente = { resolver: (v: unknown) => void; rejeitar: (e: Error) => void };
// Omit não distribui sobre uniões; esta versão sim.
type SemId<T> = T extends unknown ? Omit<T, "id"> : never;

export class Motor {
  private worker!: Worker;
  private pendentes = new Map<number, Pendente>();
  private proximoId = 1;
  private pronto!: Promise<string>;

  /**
   * @param base URL base do app (onde estão pyodide/ e py/)
   * @param sessaoSalva devolve a sessão a restaurar quando o worker (re)inicia
   */
  constructor(
    private readonly base: string,
    private readonly sessaoSalva: () => string | null = () => null,
    private readonly limiteMs = 30_000,
  ) {
    this.criarWorker();
  }

  /** Resolve com a descrição da versão quando o Python termina de carregar. */
  iniciado(): Promise<string> {
    return this.pronto;
  }

  async avaliar(entrada: string, opcoes: Opcoes): Promise<Resultado> {
    return JSON.parse(await this.chamar("avaliar_json", entrada, JSON.stringify(opcoes)));
  }

  async avaliarLatex(latex: string, opcoes: Opcoes): Promise<Resultado> {
    return JSON.parse(await this.chamar("avaliar_latex_json", latex, JSON.stringify(opcoes)));
  }

  async variaveis(): Promise<Variavel[]> {
    return JSON.parse(await this.chamar("variaveis_json"));
  }

  async apagarVariavel(nome: string): Promise<void> {
    await this.chamar("apagar_variavel", nome);
  }

  exportarSessao(): Promise<string> {
    return this.chamar("exportar_sessao_json");
  }

  /** Devolve as mensagens de erro das definições que não puderam ser restauradas. */
  async importarSessao(json: string): Promise<string[]> {
    return JSON.parse(await this.chamar("importar_sessao_json", json));
  }

  async limparSessao(): Promise<void> {
    await this.chamar("limpar_sessao");
  }

  async catalogo(): Promise<ItemCatalogo[]> {
    return JSON.parse(await this.chamar("catalogo_json")).funcoes;
  }

  async formulas(): Promise<Formula[]> {
    return JSON.parse(await this.chamar("formulas_json"));
  }

  /** Solve: `alvo` vazio = a única variável sem valor. */
  async resolverFormula(
    id: string,
    valores: Record<string, string>,
    alvo: string,
    opcoes: Opcoes,
  ): Promise<RespostaSolve> {
    return JSON.parse(
      await this.chamar("resolver_formula_json", id, JSON.stringify(valores), alvo, JSON.stringify(opcoes), ""),
    );
  }

  /** Amostra os traços do gráfico (ver `calceng.grafico.grafico`). */
  async grafico(pedido: object, opcoes: Opcoes): Promise<RespostaGrafico> {
    return JSON.parse(await this.chamar("grafico_json", JSON.stringify(pedido), JSON.stringify(opcoes)));
  }

  /** Visão Tabela (ver `calceng.grafico.tabela`). */
  async tabela(pedido: object, opcoes: Opcoes): Promise<RespostaTabela> {
    return JSON.parse(await this.chamar("tabela_json", JSON.stringify(pedido), JSON.stringify(opcoes)));
  }

  /** Lê um arquivo Touchstone (texto); `nome` dá o número de portas pela extensão (.s2p). */
  async touchstone(texto: string, nome: string): Promise<RespostaTouchstone> {
    return JSON.parse(await this.chamar("touchstone_json", texto, nome));
  }

  async smith(pedido: object): Promise<RespostaSmith> {
    return JSON.parse(await this.chamar("smith_json", JSON.stringify(pedido)));
  }

  async amplificador(pedido: object): Promise<RespostaAmplificador> {
    return JSON.parse(await this.chamar("amplificador_json", JSON.stringify(pedido)));
  }

  /** Painel de estatística (ver `calceng.estatistica`). */
  async estatistica1(pedido: object): Promise<RespostaUmaVar> {
    return JSON.parse(await this.chamar("estatistica1_json", JSON.stringify(pedido)));
  }

  async estatistica2(pedido: object): Promise<RespostaDuasVar> {
    return JSON.parse(await this.chamar("estatistica2_json", JSON.stringify(pedido)));
  }

  async inferencia(pedido: object): Promise<RespostaInferencia> {
    return JSON.parse(await this.chamar("inferencia_json", JSON.stringify(pedido)));
  }

  async probabilidade(pedido: object): Promise<RespostaProbabilidade> {
    return JSON.parse(await this.chamar("probabilidade_json", JSON.stringify(pedido)));
  }

  /** Painel de finanças (ver `calceng.financas`). */
  async tvm(pedido: object): Promise<RespostaTvm> {
    return JSON.parse(await this.chamar("tvm_json", JSON.stringify(pedido)));
  }

  async amortizacao(pedido: object): Promise<RespostaAmortizacao> {
    return JSON.parse(await this.chamar("amortizacao_json", JSON.stringify(pedido)));
  }

  async fluxoCaixa(pedido: object): Promise<RespostaFluxo> {
    return JSON.parse(await this.chamar("fluxo_caixa_json", JSON.stringify(pedido)));
  }

  async taxas(pedido: object): Promise<RespostaTaxas> {
    return JSON.parse(await this.chamar("taxas_json", JSON.stringify(pedido)));
  }

  /** Planilha (ver `calceng.planilha`). */
  async planilha(pedido: object, opcoes: Opcoes): Promise<RespostaPlanilha> {
    return JSON.parse(await this.chamar("planilha_json", JSON.stringify(pedido), JSON.stringify(opcoes)));
  }

  async planilhaImportar(expressao: string, opcoes: Opcoes): Promise<RespostaImportar> {
    return JSON.parse(await this.chamar("planilha_importar_json", expressao, JSON.stringify(opcoes)));
  }

  /** Programas do usuário (ver `calceng.programas`). */
  async executarPrograma(nome: string, codigo: string, opcoes: Opcoes): Promise<RespostaPrograma> {
    return JSON.parse(await this.chamar("programa_executar_json", nome, codigo, JSON.stringify(opcoes)));
  }

  async apagarPrograma(nome: string): Promise<void> {
    await this.chamar("programa_apagar_json", nome);
  }

  async programas(): Promise<RespostaProgramas> {
    return JSON.parse(await this.chamar("programas_json"));
  }

  private async chamar(funcao: FuncaoApi, ...args: string[]): Promise<string> {
    await this.pronto;
    return (await this.enviar({ tipo: "chamar", funcao, args }, this.limiteMs)) as string;
  }

  private criarWorker(): void {
    this.worker = new Worker(new URL("./motor.worker.ts", import.meta.url), { type: "module" });
    this.worker.onmessage = (evento: MessageEvent<Resposta>) => {
      const r = evento.data;
      const p = this.pendentes.get(r.id);
      if (!p) return;
      this.pendentes.delete(r.id);
      if (r.ok) p.resolver(r.valor);
      else p.rejeitar(new Error(r.erro));
    };
    this.pronto = (async () => {
      const versao = (await this.enviar({ tipo: "iniciar", base: this.base })) as string;
      const sessao = this.sessaoSalva();
      if (sessao) {
        await this.enviar({ tipo: "chamar", funcao: "importar_sessao_json", args: [sessao] });
      }
      return versao;
    })();
  }

  private enviar(pedido: SemId<Pedido>, limiteMs?: number): Promise<unknown> {
    const id = this.proximoId++;
    return new Promise((resolver, rejeitar) => {
      let timer: ReturnType<typeof setTimeout> | undefined;
      this.pendentes.set(id, {
        resolver: (v) => (clearTimeout(timer), resolver(v)),
        rejeitar: (e) => (clearTimeout(timer), rejeitar(e)),
      });
      if (limiteMs) {
        timer = setTimeout(() => {
          this.pendentes.delete(id);
          this.reiniciar();
          rejeitar(new Error(`cálculo interrompido após ${limiteMs / 1000} s`));
        }, limiteMs);
      }
      this.worker.postMessage({ ...pedido, id } as Pedido);
    });
  }

  private reiniciar(): void {
    this.worker.terminate();
    for (const p of this.pendentes.values()) p.rejeitar(new Error("motor reiniciado"));
    this.pendentes.clear();
    this.criarWorker();
  }
}
