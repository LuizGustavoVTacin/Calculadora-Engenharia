# Calculadora de Engenharia

Calculadora de engenharia completa, inspirada nas capacidades da HP Prime: CAS, cálculo,
álgebra linear, estatística e probabilidade, finanças, gráficos, planilha, geometria dinâmica e
programas em Python. Funciona **100% offline** e só usa ferramentas gratuitas e de código aberto.

> As ferramentas de RF, antenas, linhas de transmissão, carta de Smith, guias de onda, enlace e
> ruído saíram daqui e viraram o projeto irmão **simulador-rf** (`D:\Codigos\simulador-rf`).
> Veja o [plano de execução](docs/PLANO.md).

## Arquitetura

```
core/   Núcleo de cálculo em Python puro (SymPy, NumPy…). Sem interface; testado com pytest.
web/    Interface web/PWA (TypeScript + Vite). Roda o núcleo no navegador via Pyodide,
        num Web Worker. O Python inteiro vai empacotado no app: nada vem da internet.
web/android/    Projeto Android (Capacitor) que embala o mesmo build num APK.
web/src-tauri/  Projeto desktop (Tauri) que gera o instalador Windows.
docs/   Plano e decisões.
```

A interface conversa com o núcleo só por `calceng.api` (JSON). O mesmo build web (`web/dist`)
vira PWA, app de desktop (Tauri) e app Android (Capacitor).

## Pré-requisitos

- Python 3.12+ e Node.js 24+
- Para os testes de ponta a ponta no Windows: Microsoft Edge (já vem no Windows)

## Núcleo (Python)

```powershell
cd core
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
```

## App (web)

```powershell
cd web
npm install
npm run dev        # servidor de desenvolvimento
npm run build      # gera web/dist (baixa os pacotes Python uma única vez para web/.cache)
npm run test:e2e   # testa no Edge, inclusive em modo avião
```

`npm run dev` e `npm run build` executam antes `npm run preparar`:
- `scripts/preparar-python.mjs` copia o Pyodide, baixa os pacotes Python com conferência de
  SHA-256 e empacota `core/calceng`;
- `scripts/preparar-ativos.mjs` copia as fontes do MathLive (modo Textbook).

Baixar os pacotes é o único passo que usa a internet, e só na primeira vez.

## Instaladores (Windows e Android)

Ferramentas gratuitas, instaladas uma vez (no Windows, pelo `winget`):

| Para | Instalar |
|---|---|
| `.exe` (Tauri) | `winget install Rustlang.Rustup` e `winget install Microsoft.VisualStudio.2022.BuildTools` com a carga "Desenvolvimento para desktop com C++" (depois `rustup default stable`) |
| APK (Capacitor) | `winget install EclipseAdoptium.Temurin.21.JDK` e as [command-line tools do Android](https://developer.android.com/studio#command-line-tools-only) em `%LOCALAPPDATA%\Android\Sdk\cmdline-tools\latest`, com `platforms;android-37.0` e `build-tools;37.0.0` (pelo `sdkmanager --package_file`, porque o `.bat` corta argumentos no `;`) |

```powershell
cd web
npm run desktop:build   # → src-tauri\target\release\bundle\nsis\Calculadora de Engenharia_0.1.0_x64-setup.exe
npm run android:apk     # → android\app\build\outputs\apk\debug\app-debug.apk
```

- **Windows:** instalador NSIS (~16 MB), por usuário, sem pedir administrador. Usa a WebView2 que
  já vem no Windows 10/11. O app não tem nenhum comando nativo: é a mesma página, numa janela.
- **Android:** o APK de depuração (~22 MB, Android 8+) instala direto no celular (permita "instalar
  apps desconhecidos"). O botão Voltar fecha o painel aberto e, sem painel, sai do app. Para um APK
  de release é preciso assinar com uma chave sua (`npm run android:apk-release` e o `signingConfig`
  do Gradle); para uso próprio o de depuração basta.
- Em `android/local.properties` (fora do Git) fica `sdk.dir` com o caminho do SDK; o JDK vem de
  `JAVA_HOME`.
- No APK e no app desktop o service worker não é registrado: os arquivos já são locais.

## Usando

**Telas:** *Home* (numérica: todo nome precisa de valor, resultado decimal) e *CAS* (simbólica,
resultado exato). Cada uma tem seu histórico; variáveis e funções são compartilhadas.

**Modos de entrada:** *ALG* (texto), *TXT* (fórmula como no livro, com MathLive) e *RPN* (pilha,
como nas HP: `2` ENTER `3` `+`).

**Teclado virtual** (botão ⌨): em tela larga fica ao lado do histórico, com o bloco numérico e a
linha de edição (◀ ▶ Ans ⌫ AC; segurar repete) sempre no mesmo lugar e, acima, uma grade que troca
de página: *f(x)*, *Cálc*, *Álg*, *Estat*, *Prob* e *abc*. No celular fica embaixo da entrada e a
aba *123* alterna entre números e funções. Cada tecla de função já entra com os argumentos usuais
(`taylor(|, x, 0, 5)`) e a linha de dica mostra a sintaxe completa.

| Sintaxe | Exemplo |
|---|---|
| Variável / função | `R := 50`, `f(x) := x^2 + 1`, `2.4e9 ▶ f0`, `purge(R)` |
| Último resultado | `Ans * 2` |
| Equações | `solve(x^2 - 5x + 6 = 0, x)`, `solve({x + y = 3, x - y = 1}, {x, y})` |
| Cálculo | `diff(sin(x)^2, x)`, `integrate(x*sin(x), x, 0, pi)`, `sum(1/k^2, k, 1, oo)` |
| Séries, retas e extremos | `taylor(exp(x), x, 0, 4)`, `tangent(x^2, x, 1)`, `normalline`, `diffat(f, x, a, n)`, `limitl`/`limitr`, `implicitdiff(x^2 + y^2 = 25, x, y)`, `critpoints(x^3 - 3x, x)` ([x, f(x), tipo]), `inflection`, `fmin(f, x, a, b)`, `fmax`, `curvature` |
| Aplicações da integral | `arclen(x^2, x, 0, 1)`, `avgvalue`, `areabetween(f, g, x, a, b)`, `volrev` (discos), `volshell` (cascas), `surfrev`, `dblint(x*y, x, 0, y, y, 0, 1)`, `tplint`, `convolve(f, g, t)`, `fourierseries(x, x, 3)` |
| Métodos numéricos | `nint(exp(-x^2), x, 0, 2)`, `riemann(f, x, a, b, n)`, `trapz`, `simpson`, `newton(x^2 - 2, x, 1, 5)` |
| Várias variáveis | `dirderiv(x^2*y, [x, y], [1, 2], [3, 4])`, `hessian`, `tangentplane`, `critpoints2(x^3 - 3x + y^2, [x, y])` |
| Contagem e probabilidade | `comb(5, 2)`, `perm`, `permrep({3, 2, 1})`, `combrep`, `bayes({0.01, 0.99}, {0.95, 0.05})`, `totalprob`, `expect({xi}, {pi})`, `rvvar`, `rvstd`, `punion`, `rand()`, `randint(1, 6, 10)`, `randnorm`, `randsample`, `shuffle`, `randseed(42)` |
| Mais distribuições | `unifcdf`, `gammacdf(x, k, θ)`, `betacdf`, `weibullcdf(x, k, λ)`, `logncdf`, `hypgeopdf(k, N, K, n)`, `nbinpdf(k, r, p)` (cada uma com pdf/cdf e, nas contínuas, inversa), `binominv`, `poissinv`, `rayleighinv` |
| Mais estatística | `gmean`, `hmean`, `rms`, `range`, `cv`, `mad`, `sem`, `fivenum`, `outliers`, `trimmean`, `percentile`, `percentrank`, `cumsum`, `deltalist`, `standardize`, `freqtable`, `histcounts`, `movavg`, `ranks`, `spearman` |
| Mais testes | `ttestpaired(L1, L2)`, `anova1(L1, L2, L3)`, `vartest1`, `ftest2`, `varint1`, `corrtest(X, Y)`, `jbtest` (normalidade), `nmean(σ, E, conf)`, `nprop` (tamanho de amostra) |
| Listas (elemento a elemento) | `{1, 2, 3} * 2`, `normcdf({0, 1, 2})`, `seq(k^2, k, 1, 5)` |
| Matrizes | `[[1, 2], [3, 4]]^-1`, `det(M)`, `rref(M)`, `rank(M)`, `eigvals(M)`, `eigvects(M)` ({P, D}), `charpoly(M, x)`, `nullspace(M)`, `lu(M)`, `qr(M)`, `chol(M)`, `svd(M)`, `cond(M)`, `expm(M)`, `kron(A, B)` |
| Vetores e sistemas | `norm([3, 4])`, `dot(u, v)`, `cross(u, v)`, `linsys([[1, 1], [1, -1]], [3, 1])` (infinitas soluções viram parâmetros τ0, τ1…) |
| Polinômios | `proot({1, -3, 2})`, `pcoeff({1, 2})`, `polyval({1, -3, 2}, 5)`, `coeffs(2x^3 - x + 5, x)`, `roots(p, x)`, `factor(p)`, `apart(1/(x^2 - 1), x)`, `quo`, `rem`, `gcd`, `lcm` |
| Teoria dos números | `factorint(360)`, `isprime(97)`, `nextprime(100)`, `divisors(36)`, `totient(36)`, `powmod(3, 200, 13)`, `iegcd(240, 46)`, `crt({2, 3, 2}, {3, 5, 7})`, `todigits(255, 16)` |
| EDOs | `desolve(y'' + 4y' + 4y = 0, x, y)`, `desolve(y'' + y = 0, x, y, {1, 0})` (condições em x0 = 0), `odesolve(x*y, x, y, 0, 1, 1)` (numérica) |
| Transformadas | `laplace(t*exp(-2t), t, s)`, `ilaplace(1/(s^2 + 3s + 2), s, t)`, `fourier(exp(-t^2), t, w)`, `ifourier`, `ztrans(a^n, n, z)`, `iztrans(z/((z - 1)*(z - 2)), z, n)`, `fft({1, 2, 3, 4})`, `ifft` |
| Cálculo vetorial | `grad(f, [x, y, z])`, `divergence(F, [x, y, z])`, `curl(F, [x, y, z])`, `laplacian(f, [x, y])`, versões `…cyl` ([ρ, φ, z]) e `…sph` ([r, θ, φ]), `jacobian(F, [x, y])`, `cart2sph(1, 1, 1)`, `sph2cart`, `cart2cyl`, `cyl2cart` |
| Triângulos | `trisss(3, 4, 5)`, `trisas(3, 90°, 4)`, `triasa(30°, 10, 60°)`, `triaas(30°, 60°, 5)`, `trissa(6, 8, 35°)` (caso ambíguo: uma linha por solução), `triarea(3, 4, 5)` |
| Estatística | `mean(L, [freq])`, `median`, `mode`, `variance` (amostral), `pvariance`, `stddev`, `pstddev`, `quartiles(L)`, `iqr`, `quantile(L, 0.9)`, `skewness`, `kurtosis`, `zscore(x, μ, σ)` |
| Distribuições | `normcdf(1.96)`, `norminv(0.975)`, `qfunc(3)`, `qinv(1e-6)`, `tcdf/tinv(p, ν)`, `chi2cdf/chi2inv`, `fcdf/finv`, `binompdf/binomcdf(k, n, p)`, `poisspdf/poisscdf`, `geompdf`, `exppdf/expcdf/expinv`, `rayleighpdf/rayleighcdf`, `ricepdf/ricecdf`, `marcumq(a, b)` |
| Regressão | `linfit(X, Y)`, `polyfit(X, Y, 2)`, `expfit`, `logfit`, `powfit`, `rsquared(X, Y, f)`, `corr(X, Y)`, `cov(X, Y)` |
| Inferência | `ztest1(x̄, μ0, σ, n, cauda)`, `ttest1(L, μ0)`, `ttest2(L1, L2)` (Welch), `proptest1`, `proptest2`, `zint1`, `tint1(L, 0.95)`, `zint2`, `tint2`, `propint1`, `propint2`, `chi2gof(obs, esp)`, `chi2ind([[20, 30], [30, 20]])`, `slopetest(X, Y)`, `slopeint` — resultados como `{t = 2.4, gl = 15, p = 0.0298}`; cauda −1, 0 ou 1 |
| TVM | `tvmpmt(360, 9, 200000, 0, 12)` → −1609,25 (N, I%YR, PV, FV, P/YR), `tvmfv`, `tvmpv`, `tvmn`, `tvmi` (numérica); opcionais C/YR e início = 1 (BEGIN). Sinais da HP: recebido +, pago − |
| Fluxo de caixa | `npv(10, {-1000, 300, 400, 500})`, `irr({-1000, 300, 400, 500})` (todas as TIRs se houver várias), `irr({-1000, 100}, {1, 12})` (repetições), `mirr(CFs, 10, 12)`, `payback`, `dpayback(CFs, 10)`, `profindex` |
| Taxas e juros | `effrate(12, 12)`, `nomrate`, `eqrate(12, 12, 1)` (12 % a.a. ao mês), `realrate(13.75, 4.5)`, `cont2eff`, `eff2cont`, `simplefv(1000, 2, 6)`, `comdisc` (comercial), `ratdisc` (racional) |
| Amortização e depreciação | `price(1000, 2, 4)`, `sac`, `sam` (matriz [k, prestação, juros, amortização, saldo]), `deprsl`, `deprsoyd`, `deprdb(custo, residual, vida, ano, [fator])` |
| Lógica e listas | `ifte(x > 0, 1, -1)` (por partes se a condição for simbólica), `count({1, 5, 8}, x > 4)`, `sum([[1, 2], [3, 4]])` (soma da matriz toda) |
| Complexos | `(1 + 2j)(3 - j)`, `10∠45°`, `abs(3 + 4i)`, `arg(i)` |
| Ângulos | `sin(30°)` funciona em qualquer modo |
| Números | `round(pi, 3)`, `round(1234, -2)` |
| Constantes | `c0`, `mu0`, `eps0`, `kB`, `qe` |

O botão **Fx** abre o **Solve**: escolha uma fórmula (lei de Ohm, potência, divisor de tensão,
reatâncias, ressonância LC, carga RC, áreas e volumes, Pitágoras, movimento uniformemente variado,
energia cinética, gás ideal, juros compostos), preencha todas as variáveis menos uma (ou marque a incógnita) e resolva. Os campos
aceitam prefixos SI (`2.4G`, `47p`, `10k`) e expressões com suas variáveis. A solução vai para o
histórico e pode ser guardada como variável.

O botão **Gr** abre os **gráficos**. Cada traço pode ser uma função `y(x)`, uma curva
paramétrica `x(t), y(t)`, uma polar `r(θ)` (em escala linear ou em dB, normalizada ao máximo),
uma sequência `u(n)` (explícita, ou recursiva com `u(n-1)`, `u(n-2)` e termos iniciais) ou uma
relação em x e y: `x^2 + y^2 < 4` pinta a região e `x^2 + y^2 = 4` traça a curva. Nomes sem
valor (`a*sin(b*x)`) viram **sliders**. Zoom e arraste recalculam as curvas na nova janela, e a
visão **Tabela** lista os valores de cada traço. Há **modelos** prontos (senoide, Lissajous,
rosácea, Fibonacci, região entre curvas). Ângulos seguem a unidade da calculadora; a polar pode
ficar com 0° no topo e sentido horário.

O botão **x̄** abre o painel de **estatística**:
- *1 variável*: resumo (média, desvios, quartis, assimetria…), histograma e box plot, com
  frequências opcionais.
- *2 variáveis*: dispersão com o ajuste escolhido, comparação do R² dos seis modelos, resíduos e
  um botão que copia `f(x) := …` para usar na calculadora.
- *Inferência*: testes z, t, de proporção, χ² e da inclinação da regressão, ou o intervalo de
  confiança; mostra a decisão e a distribuição sob H0 com a região crítica.
- *Probabilidades*: P(X ≤ b), P(X ≥ a), P(a ≤ X ≤ b) ou a inversa, para 11 distribuições
  (incluindo Rayleigh e Rice), com a área sombreada.

Os dados podem ser digitados (espaço, vírgula, ponto e vírgula ou linha), colados de uma
planilha em português (vírgula decimal, um valor por linha) ou vir de uma lista da calculadora:
basta escrever `L1` ou `seq(k^2, k, 1, 10)` no campo.

O botão **Fin** abre o painel de **finanças** (taxas sempre em %):
- *TVM*: os cinco campos da HP (N, I%YR, PV, PMT, FV); marque o que quer resolver. P/YR, C/YR
  e BEGIN/END, taxa efetiva, juros totais, diagrama de fluxo (fora de escala) e saldo.
- *Amortização*: Price, SAC, SAM ou americano, com carência; tabela completa, composição de cada
  prestação (juros × amortização) e saldo devedor.
- *Fluxo de caixa*: VPL, TIR (todas, se houver mais de uma), TIRM, payback simples e descontado,
  índice de lucratividade, acumulados e o perfil VPL(i).
- *Taxas*: converte uma taxa efetiva, nominal ou contínua para todos os períodos (dia a ano,
  ano comercial de 360 dias) e calcula a taxa real com a inflação.

O botão **▦** abre a **planilha** (26 colunas × 200 linhas). Cada célula aceita número (vírgula
ou ponto), texto ou fórmula começando por `=`: `=A2*B2^2`, `=sum(C2:C4)`, `=R*A1` (variáveis da
calculadora), `=diff(A1, x)` (simbólico no modo CAS), `=ifte(A1 > 0, 1, 0)`. Intervalos viram
listas (`A1:A5`) ou matrizes (`A1:C3`); vazias valem 0; ciclos e erros aparecem como `#ERRO`, com a
mensagem na barra de status. O botão **Exato/≈ Decimal** alterna a exibição. Teclado de planilha:
setas, Enter, Tab, F2, Delete, Shift para selecionar, Ctrl+C/X/V (colar de outra planilha também
funciona), Ctrl+D preenche para baixo ajustando referências (o `$` fixa coluna ou linha) e Ctrl+Z.
**→ Variável** guarda um intervalo na calculadora como lista ou matriz; **← Colar aqui** faz o
contrário. Nas fórmulas, nomes como `L1` são células (como em toda planilha).

O botão **△** abre a **geometria dinâmica**: pontos livres que se arrastam (com encaixe opcional na
grade), segmento, reta, semirreta, círculo (centro e ponto, ou três pontos), ponto médio,
perpendicular, paralela, mediatriz, bissetriz, interseção, polígono (área e perímetro), distância e
ângulo. Tudo que depende de um ponto acompanha o arraste. A janela Álgebra mostra coordenadas,
equações e medidas, e o botão → de cada linha guarda o objeto na calculadora (ponto como vetor,
reta e círculo como expressão igual a zero, medidas como número). Roda do mouse dá zoom; arrastar o
fundo desloca a vista; Ctrl+Z desfaz.

A linha **Criar por coordenadas** cria os objetos sem clicar: escolha o tipo e digite, por exemplo,
`(2, 3)` ou `P = (2, 3)` (ponto), `(0, 0) (3, 4)` ou `A B` (segmento, reta…), `(1, 2) 3` (círculo
por centro e raio), `(0, 0) (4, 0) (4, 3)` (polígono) ou uma equação: `y = 2x + 1`,
`3x + 2y = 6`, `(x − 1)² + (y + 2)² = 9`. Aceita contas simples (`(sqrt(2), 1/2)`, `(2 pi, 0)`) e
vírgula decimal com ponto e vírgula entre as coordenadas (`(2,5; 3)`). Na janela Álgebra, o botão
✎ abre os campos para digitar as coordenadas de um ponto livre ou o raio de um círculo; o que
depende dele acompanha. **Enquadrar** ajusta a vista para mostrar toda a construção.

O botão **Py** abre o editor de **programas Python**. As funções públicas de um programa viram
funções da calculadora ao clicar em **Executar** (Ctrl+Enter); `print` aparece na saída e erros
apontam a linha. Os programas usam SymPy, `math`, NumPy, as funções do catálogo, as constantes,
`calc("expressão")` e `valor("R")`, e ficam salvos com a sessão. Há exemplos (Bhaskara, bissecção,
Fibonacci). Um laço sem fim é interrompido em 30 s sem travar a interface.

O botão **Cat** abre o catálogo com todos os comandos, descrição e exemplo. Em **⚙** ficam o
formato numérico (padrão, fixo, científico, engenharia), as casas decimais e a forma dos
complexos (retangular ou polar). Tudo (configurações, histórico, variáveis, pilha) fica salvo
no aparelho.

Convenções: `log(x)` é base 10, `ln(x)` é natural, `log(x, b)` usa a base `b`; `i` e `j` são
a unidade imaginária. Decimais digitados são tratados como frações exatas (`0.1 + 0.2` = `0.3`).
