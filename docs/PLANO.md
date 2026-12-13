# Plano de execução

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
| Núcleo | Python: SymPy, mpmath, NumPy, SciPy, scikit-rf (F4), numpy-financial (F7) |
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
| **F4** | Carta de Smith, parâmetros S, Touchstone, guias de onda | |
| **F5** | Matrizes, polinômios e frações parciais, teoria dos números, EDOs, transformadas, cálculo vetorial, triângulos | |
| **F6** | Estatística e inferência | |
| **F7** | Finanças (TVM, VPL/TIR, Price/SAC, taxas) | |
| **F8** | Planilha, geometria dinâmica, editor de programas Python | |
| **F9** | Layout mobile, APK (Capacitor), instalador Windows (Tauri) | |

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
- **Atenuação por chuva (ITU-R P.838)** ficou para depois: precisa da tabela oficial de
  coeficientes k e α, que será transcrita da recomendação, não de memória.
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
- **scikit-rf** não vem no Pyodide: na F4, o wheel (Python puro) será empacotado localmente.
- **Tauri** exige Rust e as ferramentas de build do Visual Studio (ambos gratuitos), a instalar
  na F9.
