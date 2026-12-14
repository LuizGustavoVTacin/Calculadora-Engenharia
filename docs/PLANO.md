# Plano de execução

## Divisão do projeto (dezembro de 2026)

O projeto foi dividido em dois:

- **Calculadora de Engenharia** (este repositório): motor CAS, cálculo, matrizes, polinômios,
  EDOs, transformadas, cálculo vetorial, triângulos, estatística e inferência, distribuições,
  finanças, gráficos, planilha, geometria dinâmica e programas Python. O Solve passou a ter
  fórmulas gerais (eletricidade básica, geometria, física, juros).
- **simulador-rf** (`D:\Codigos\simulador-rf`, clone deste histórico): conversões de RF, linhas
  de transmissão, antenas e arranjos, carta de Smith, parâmetros S, Touchstone, guias de onda,
  enlace/propagação e ruído. É lá que essa parte continua evoluindo, como simulador.

Saíram daqui os módulos `funcoes/{rf, linhas, antenas, enlace, ruido, redes, guias}.py`,
`microondas.py`, o painel de micro-ondas, os modelos de antena dos gráficos, a página RF do
teclado e as constantes `eta0`, `T0` e `Rearth`. O motor é o mesmo nos dois projetos (cópia, não
dependência compartilhada). O que segue abaixo é o plano original: as partes sobre telecom,
antenas e micro-ondas (F2, F3, F4) ficam como histórico e valem para o simulador-rf.

## Rodada de dezembro de 2026 (depois da divisão)

- **Teclado virtual** refeito: lugar fixo ao lado do histórico em tela larga, bloco numérico e
  linha de edição sempre visíveis, páginas f(x), Cálc, Álg, Estat, Prob e abc, linha de dica com
  a sintaxe, repetição ao segurar ⌫ ◀ ▶.
- **Cálculo** (`funcoes/calculo.py`): Taylor, tangente/normal, limites laterais, derivada
  implícita, pontos críticos e de inflexão, mínimo/máximo em intervalo, curvatura, comprimento de
  arco, valor médio, área entre curvas, volumes e área de revolução, integrais dupla e tripla,
  convolução, integração numérica, Riemann/trapézios/Simpson, Newton, derivada direcional,
  hessiana, plano tangente, pontos críticos de f(x, y) e série de Fourier.
- **Probabilidade e estatística** (`funcoes/probabilidade.py`, `distribuicoes.py`): contagem,
  Bayes, variável aleatória discreta, números aleatórios com semente, distribuições gama, beta,
  Weibull, lognormal, hipergeométrica e binomial negativa (também no painel de probabilidades),
  mais medidas descritivas, teste t pareado, ANOVA de um fator, testes de variância, correlação
  e normalidade (Jarque-Bera) e tamanho de amostra.
- **Geometria**: criação de objetos por coordenadas digitadas (pontos, segmentos, retas,
  círculos por centro e raio, polígonos, equações de reta e de círculo), edição das coordenadas
  na janela Álgebra e botão Enquadrar.

## Premissas

- **Custo zero:** só ferramentas e bibliotecas gratuitas e de código aberto. Sem lojas pagas: a
  distribuição é por PWA, `.exe` (Tauri) e APK (Capacitor) instalados direto.
- **100% offline:** o Pyodide, os pacotes Python, as fontes e as tabelas de referência vão dentro
  do app. Não há CDN, conta, servidor nem nuvem. O CI tem um teste de "modo avião".
- **Foco:** telecomunicações e antenas (mestrado), além de cálculo, matemática geral, gráficos,
  estatística e finanças.
- **Visual próprio:** inspirado nas funções da HP Prime, sem copiar marca nem layout.
- **Confiabilidade:** as fórmulas de RF trazem a equação e a referência, e têm teste com os
  exemplos resolvidos dos livros (Balanis, Pozar).

## Pilha

| Parte | Ferramenta |
|---|---|
| Núcleo | Python: SymPy, mpmath, NumPy (redes de micro-ondas e Touchstone implementados no próprio núcleo) (finanças implementadas no próprio núcleo, F7) |
| Execução no app | Pyodide (Python 3.14 em WebAssembly), num Web Worker |
| Interface | TypeScript + Vite, KaTeX; MathLive (F1), Plotly.js (F3), JSXGraph (F8) |
| Offline | Service worker (vite-plugin-pwa / Workbox) pré-carregando tudo |
| Testes | pytest + ruff (núcleo), Playwright (app, inclusive offline) |
| Empacotamento | Tauri (desktop) e Capacitor (Android), na F9 |

## Fases

| Fase | Entrega | Estado |
|---|---|---|
| **F0** | Repositório, núcleo com testes, app com Pyodide empacotado localmente, teste offline, CI | **Concluída** |
| **F1** | Telas Home e CAS, modos Textbook/Algébrico/RPN, histórico, variáveis, listas, complexos, catálogo de comandos, teclado virtual | **Concluída** |
| **F2** | Telecom I: conversões de RF, linhas de transmissão, enlace, ruído + Solve integrado às fórmulas | **Concluída** |
| **F3** | Gráficos (funções, paramétricas, polares, sequências, inequações) com visão Tabela e sliders + antenas e arranjos | **Concluída** |
| **F4** | Carta de Smith, parâmetros S, Touchstone, guias de onda | **Concluída** |
| **F5** | Matrizes, polinômios e frações parciais, teoria dos números, EDOs, transformadas, cálculo vetorial, triângulos | **Concluída** |
| **F6** | Estatística e inferência | **Concluída** |
| **F7** | Finanças (TVM, VPL/TIR, Price/SAC, taxas) | **Concluída** |
| **F8** | Planilha, geometria dinâmica, editor de programas Python | **Concluída** |
| **F9** | Layout mobile, APK (Capacitor), instalador Windows (Tauri) | **Concluída** |

## Detalhes por área

**Telecom e antenas**
- Conversões de RF: dBm/dBW/dBi/dBd/dBµV, VSWR/Γ/RL, λ com εr.
- Linhas de transmissão: coaxial, microfita, stripline, CPW; Zin(ℓ), λ/4, stubs, casamento.
- Antenas: dipolo, monopolo, espira, patch retangular, corneta, refletor, helicoidal; HPBW,
  diretividade, área efetiva, polarização.
- Arranjos: fator de arranjo, uniforme, binomial, Dolph-Chebyshev, varredura, grating lobes.
- Enlace e propagação: Friis, FSPL, link budget, Fresnel, horizonte, dois raios, Hata/COST-231,
  ITU-R P.838.
- Ruído: NF e temperatura, Friis em cascata, kTB, G/T, sensibilidade, Eb/N0.
- Micro-ondas: S/Z/Y/ABCD/T, estabilidade, guias de onda, Touchstone.
- Eletromagnetismo: profundidade pelicular, Fresnel/Brewster, operadores vetoriais em 3 sistemas
  de coordenadas, Bessel/Hankel/Legendre.
- Sinais: FFT, filtros, BER teórica, função Q, Shannon.

**Equivalentes da HP Prime:** Function, Advanced Graphing, Graph 3D, Geometry, Spreadsheet,
Statistics 1Var/2Var, Inference, Solve, Linear Solver, Triangle Solver, Finance, Parametric,
Polar, Sequence, Explorers (como sliders), Python, visões Símbolo/Gráfico/Tabela, unidades e
constantes, catálogo de comandos.

**Fora do escopo:** Data Streamer (sensores da HP), Exam Mode, Wireless Classroom.

## Notas técnicas

- **Segurança do parser:** o `parse_expr` do SymPy executa código Python. O motor bloqueia
  aspas, `__`, acesso a atributos, `lambda` e `import`, remove os builtins e tira do namespace as
  funções do SymPy que interpretam texto.
- **Limite de tempo:** um cálculo que passe de 30 s faz o worker ser descartado e recriado.
- **Decimais exatos:** `0.1` é lido como 1/10. As contas são exatas e o valor decimal só aparece
  na hora de mostrar, sem lixo de ponto flutuante.
- **Nomes:** só os comandos documentados no catálogo são protegidos. Os demais nomes do SymPy
  (ex.: `Gt`, `Lt`) podem ser variáveis do usuário.
- **Textbook:** o LaTeX do MathLive é convertido para a sintaxe algébrica por
  `calceng/latex_entrada.py` e segue pelo mesmo motor. Em LaTeX, `xy` é x·y; uma sequência de
  letras só vira um nome se for conhecida (comando ou variável do usuário).
- **Referências da F2:** microfita, stripline e rede L conferidas com os exemplos 3.6, 3.7 e
  5.1 do Pozar (*Microwave Engineering*); CPW pela fórmula de integrais elípticas (no ar com
  k = 1/√2, Z0 = 30π). Os testes ficam em `core/tests/test_f2.py`.
- **Atenuação por chuva (ITU-R P.838-3):** `raink`, `rainalpha` e `rainatt` (γ = k·R^α em dB/km,
  f em GHz, R em mm/h, com inclinação da polarização e elevação). Os coeficientes das Tabelas 1 a
  4 foram transcritos da implementação de referência ITU-Rpy (o site da ITU recusa download
  automático do PDF) e os testes conferem k e α com valores da Tabela 5 (1, 4, 10, 30 e 100 GHz).
- **Fórmulas empíricas saem em decimal:** Hata, COST-231 e a análise/síntese de microfita e
  stripline têm coeficientes decimais; só com argumentos inteiros a forma exata virava uma
  expressão enorme (erro do Python em `hata(900, 30, 2, 1)`, minutos em `msw(50, 1, 3)`). O
  registro tem a opção `aproximada=True`, que entrega o resultado numérico em decimal.
- **Solve:** cada fórmula é isolada simbolicamente uma vez por incógnita (com cache) e só depois
  recebe os números. Resolver já com os números substituídos podia travar o SymPy. Se não houver
  forma fechada, usa `nsolve`.
- **Simplificação:** expressões muito grandes (mais de 60 operações) não passam por `simplify`,
  que podia levar minutos. Com decimais na entrada, o que aparece é o valor aproximado, e
  `simplify` nem roda.
- **Testes de ponta a ponta** usam a porta 4391 (`CALCENG_PORTA` muda), para não pegar o
  servidor de outro projeto na 4173 por engano.
- **Gráficos:** o núcleo amostra as curvas (o texto passa pelo parser seguro e só a árvore do
  SymPy é compilada com `lambdify` para NumPy; sem equivalente no NumPy, avalia ponto a ponto
  com mpmath). Singularidades removíveis (sin(x)/x em 0) são preenchidas pelos vizinhos e
  assíntotas (tan, 1/x) viram buracos. Parâmetros são os nomes sem valor fora de chamadas de
  função; entram como números antes da compilação (funções como `af` exigem N inteiro), com
  cache das funções compiladas. Regiões implícitas: o núcleo manda F = esquerda − direita numa
  grade 201×201 e a interface pinta a região e traça a borda F = 0 (tracejada em < e >).
- **Plotly** (`plotly.js-dist-min`, ~4,6 MB) é carregado sob demanda num pedaço à parte, e o
  service worker o pré-carrega junto com o resto. As URLs de mapas do pacote não são usadas.
- **Cores dos traços:** paleta categórica validada para daltonismo nos temas claro e escuro;
  cada traço guarda sua posição na paleta (a cor não muda quando outro traço é removido).
- **Antenas:** ângulos são recebidos e devolvidos em radianos; o registro marca quais
  argumentos e resultados são ângulos, e o motor converte no modo DEG. Conferido com Balanis:
  dipolo de meia onda (73,08 Ω; 1,641 = 2,15 dBi), onda inteira (D0 = 2,41), patch do exemplo
  14.1. Dolph-Chebyshev testado pela propriedade (todos os lóbulos secundários a −R dB).
  `dipoler` é referida ao máximo de corrente (Balanis); `dipolerin` dá a resistência no centro.
- **Sem scikit-rf (decisão da F4):** o scikit-rf 2.3 exige SciPy e pandas, o que somaria dezenas
  de MB ao pacote offline e atrasaria a abertura do app, para usar uma parte pequena dele. As
  conversões S/Z/Y/ABCD/T, estabilidade, ganhos, círculos, tocos e a leitura de Touchstone foram
  implementadas no núcleo (`funcoes/redes.py` simbólico, `microondas.py` numérico e vetorizado na
  frequência) e conferidas com o Pozar: exemplos 12.2 e 12.3 (K = 1,195, ΓS = 0,872∠123,4°,
  ΓL = 0,876∠61,0°, MAG = 16,7 dB), 5.2 (tocos a 0,110λ e 0,259λ; o teste confere que a admitância
  vira Y0) e 3.1 (αd = 0,119 Np/m, αc = 0,050 Np/m).
- **Matrizes exatas:** inverter matrizes de exponenciais exatas (0.72∠-116° vira e^{-29πi/45})
  podia travar o SymPy por minutos. Matrizes numéricas com entradas complicadas viram decimais de
  30 dígitos antes das contas; entradas simples (0, 1, 1/3) continuam exatas no CAS.
- **Touchstone:** número de portas pela extensão `.sNp` ou por `[Number of Ports]`; no quadripolo a
  ordem do arquivo é 11 21 12 22 (ou 12_21 na 2.0); Y e Z vêm normalizados por R na 1.x e em
  ohms/siemens na 2.0; o bloco de ruído é detectado pela frequência que volta a cair e ignorado.
  Referências diferentes por porta e matrizes Lower/Upper ainda não são suportadas.
- **Derivadas com apóstrofo (F5):** `y'` e `y''` viram `deriv_(y, 1)` e `deriv_(y, 2)` no
  pré-processamento, e só `desolve` sabe interpretá-las (fora dele é erro). O apóstrofo continua
  proibido em qualquer outra posição, para não abrir strings no parser. No modo Textbook o
  MathLive escreve `y^{\prime}`, que o conversor de LaTeX traduz para `y'`.
- **Ângulos em resultados compostos:** `retorna_angulo` aceita as posições dos ângulos numa
  lista ou vetor (ou as colunas, numa matriz de várias linhas). Assim `triasa`, `trissa` e
  `cart2sph` devolvem os lados intactos e os ângulos na unidade da calculadora.
- **Fourier na convenção de engenharia:** F(ω) = ∫ f(t)·e^(−jωt) dt. O SymPy usa a frequência
  comum (e^(−2πikx)), então `fourier` troca k = ω/2π.
- **Transformada Z inversa:** por frações parciais de F(z)/z, com cada termo A/(z − p)^k virando
  A·C(n, k−1)·p^(n−k+1). Funciona para F(z) racional e sequência causal, o que cobre os casos
  de filtros digitais.
- **Autovalores numéricos:** matrizes com decimais vão para o NumPy (`eig`); as exatas ficam no
  SymPy (raízes exatas, multiplicidade e `diagonalize`).
- **Comparações de Float no SymPy ≥ 1.13:** `Float(1.0) == 1` é False. Isso valeu nos testes e na
  impressão de `1.0*i` (agora `i`).
- **Distribuições sem SciPy (F6):** cdf, sf e inversas em mpmath com 30 dígitos (beta e gama
  incompletas; Q de Marcum por integração). A inversa isola a raiz por bissecção com 3 dígitos e
  refina por Newton com a densidade; isso foi o que levou a inversa de Rice de ~7 s para ~1,5 s.
  As caudas superiores usam a sf, sem o cancelamento de 1 − cdf. Conferidas com valores de
  tabela e por identidades (t com ν = 1 é Cauchy, F(1, ν) = t², χ²(2) é exponencial, Rice com
  ν = 0 é Rayleigh).
- **Convenções estatísticas:** variância amostral por n − 1; quartis pela mediana de cada metade
  (HP Prime/TI); `quantile` pelo tipo 7 do R (Excel); assimetria e curtose ajustadas do Excel;
  ajustes exponencial, logarítmico e de potência pela reta linearizada, como nas calculadoras.
  Com dados racionais os ajustes polinomiais são exatos (equações normais no SymPy).
- **Resultados nomeados:** testes devolvem listas de igualdades (`{t = 2.4, gl = 15, p = …}`). As
  igualdades agora aparecem como `x = 2` em vez de `Eq(x, 2)` (o motor lê de volta igual).
- **Finanças sem numpy-financial (F7):** TVM pela equação da HP,
  PV·(1+i)^N + PMT·(1+i·S)·((1+i)^N − 1)/i + FV = 0, com S = 1 em BEGIN e a taxa por período
  (1 + I%YR/(100·C/YR))^(C/YR/P/YR) − 1. N, PV, PMT e FV são exatos; I%YR é numérica (varredura
  e `findroot`). A TIR vem das raízes reais do polinômio em v = 1/(1 + i), refinadas no mpmath,
  e por isso aparecem todas quando há várias trocas de sinal. Taxas em %; sinais da HP (recebido +,
  pago −); conversões de período em ano comercial de 360 dias. Conferido com o financiamento
  200 000 / 360 meses / 9 % (PMT = 1 609,25), 12 % a.a. nominal = 12,6825 % efetiva e identidades
  (VPL na TIR = 0, ida e volta das cinco variáveis do TVM, soma das depreciações).
- **Planilha (F8):** o núcleo recebe só o texto das células, monta o grafo de dependências,
  calcula em ordem topológica (ciclos marcados) e avalia cada fórmula como `A1 := …` numa cópia
  da sessão; por isso as fórmulas veem variáveis, funções e programas, e respeitam CAS/Home e
  graus/radianos, sem criar variáveis na calculadora. O ajuste de referências relativas ao
  copiar/preencher é feito na interface.
- **Geometria dinâmica (F8):** só na interface (SVG), em ponto flutuante, para o arraste ser
  instantâneo; cada objeto guarda as referências aos pais e tudo é recalculado em ordem a cada
  movimento. Interseções fora do trecho de segmentos/semirretas ficam indefinidas (e voltam quando
  existirem). A exportação para a calculadora usa 12 algarismos.
- **Programas (F8):** Python completo, rodando no Pyodide do próprio usuário (não há servidor);
  as funções públicas são embrulhadas para converter o retorno (números, listas, arrays NumPy,
  objetos SymPy) e entram no namespace do motor abaixo das variáveis do usuário. Nomes de comandos
  da calculadora não podem ser sobrescritos. A sessão salva guarda o código; ao restaurar, os
  programas rodam antes das definições (e os que falharem rodam de novo depois delas).
- **Guia circular:** o mpmath conta x = 0 como primeiro zero de J0′; o TE01 usa p′01 = 3,8317.
- **Carta de Smith:** traço `scattersmith` do Plotly (impedância normalizada). Círculos no plano Γ
  são enviados como z = (1 + Γ)/(1 − Γ), sem os pontos com |Γ| > 1.
- **Celular (F9):** abaixo de 720 px as ferramentas viram uma faixa com rolagem lateral (a página
  nunca rola de lado), os painéis ocupam a tela inteira (o `<dialog>` tem `max-width` padrão do
  navegador, que precisou ser anulado), as barras laterais vão para cima, a barra do Plotly some
  e a geometria ganha zoom por botões e área de toque maior. `env(safe-area-inset-*)` respeita o
  entalhe da tela no APK. Teste e2e garante largura ≤ 390 px e painéis em tela cheia.
- **Empacotamento (F9):** Tauri 2 (Rust 1.100, MSVC 14.44) gera instalador NSIS por usuário;
  Capacitor 9 (JDK 21, SDK 37, minSdk 26) gera o APK. Os dois carregam `web/dist` sem
  servidor; nada no lado nativo além da janela (e do botão Voltar no Android). O app desktop foi
  conferido pela depuração remota da WebView2 (Pyodide carrega, CAS e finanças respondem), e o
  APK no emulador (Android 16, WebView 133) pelo CDP do WebView: Python carrega, CAS, FFT,
  distribuições e gráficos funcionam, sem erros no console, o conteúdo fica abaixo da barra de
  status, e o Voltar fecha o painel e depois sai do app. A depuração do WebView fica ligada só no
  APK de depuração (padrão do Capacitor). O
  servidor local do Capacitor entrega `.wasm` e `.mjs` com o MIME certo, que é o que o Pyodide
  exige. Ícones gerados por `tauri icon` a partir de `web/public/icone.svg` (também os do Android,
  com fundo adaptativo escuro e splash escuro no lugar do logotipo do Capacitor).
