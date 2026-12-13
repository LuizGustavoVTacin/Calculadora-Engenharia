// Tipos mínimos do Plotly (pacote plotly.js-dist-min, sem tipos próprios): só o que o app usa.
declare module "plotly.js-dist-min" {
  const Plotly: {
    react(el: HTMLElement, data: object[], layout: object, config?: object): Promise<unknown>;
    purge(el: HTMLElement): void;
    Plots: { resize(el: HTMLElement): void };
  };
  export default Plotly;
}
