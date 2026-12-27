# SPEC: The Manager's Seat

## 1. A ideia

Gerires um CLO durante 12 trimestres. Os loans degradam-se, alguns entram em default, aparecem oportunidades de compra. Em cada trimestre decides, e a cascata mostra quem recebe e quem fica a seco.

Por baixo está um motor testado de cash flows. A mesma mecânica (carteira, dívida por camadas, testes, distribuição) serve para explicar veículos de private debt com alavancagem.

**Público:** recrutadores, que precisam de perceber depressa; e profissionais de crédito, que vão tentar apanhar erros.

## 2. A experiência

### 2.1 The Cascade: ver o dinheiro
- O dinheiro entra no topo e desce por níveis: despesas, Classe A, B, testes, C, D, E, equity.
- Cada classe é um reservatório que enche até ao valor devido.
- Cada teste OC/IC é uma comporta. Se falha, fecha à vista e o dinheiro é desviado para amortizar a classe mais sénior.
- Clicar em qualquer fluxo abre o painel **Why?**: regra em linguagem simples, fórmula, valores usados e resultado.
- Dá para pausar, recuar e comparar dois trimestres.

### 2.2 The Seat: decidir
Uma sessão tem 12 trimestres: 8 de reinvestimento e 4 de amortização. No fim, a carteira é vendida a preço de mercado e a equity recebe o que sobra depois de paga a dívida.

Em cada trimestre:
1. **Notícias:** mudanças de rating, defaults e sinais imperfeitos sobre alguns emitentes.
2. **Decisão:** até 3 ações, entre vender um loan e comprar um dos 5 que o mercado oferece. Não agir também é uma opção. Na amortização só se pode vender.
3. **Pré-visualização:** impacto da decisão em OC, rating médio e spread, antes de confirmar.
4. **Pagamento:** a cascata corre.

Os dilemas têm de ser reais:
- Vender já um loan a 80 e assumir a perda, ou esperar e arriscar o default.
- Comprar barato para ganhar par, piorando a qualidade da carteira.
- Comprar um loan com melhor spread que demora mais a liquidar.

No fim, um relatório de uma página mostra a IRR da equity, as classes pagas por inteiro, a decisão que mais custou e a comparação com um gestor automático que enfrentou **exatamente os mesmos acontecimentos**. O resultado pode ser partilhado por link, com a seed e as decisões.

### 2.3 Break It: partir a estrutura (abandonada)
Trocada pelo verificador de trades da secção 2.7, em dezembro de 2026. Fica descrita para o caso de se retomar.

Stress test ao contrário: escolhes uma classe e a app procura a menor subida de defaults que lhe causa perda, para uma dada recuperação.
- Mapa de calor de defaults contra recuperações, com a fronteira de perda de cada classe.
- Clicar num ponto do mapa abre esse cenário na Cascade, para ver como aconteceu.

### 2.4 Primeira visita
Um percurso guiado de 90 segundos: um trimestre normal, um default, um teste que falha, o dinheiro a mudar de direção. Pode ser saltado.

### 2.5 Aspeto
Sóbrio e com personalidade, longe do dashboard genérico. A Cascade é a protagonista. Em desktop tudo funciona; em telemóvel funcionam pelo menos o percurso guiado e a Cascade. Respeita `prefers-reduced-motion` e nunca comunica estado só pela cor.

### 2.6 Ajuda em cada momento
A app tem de servir a quem nunca viu um CLO por dentro.
- **What is happening:** uma frase simples, sempre visível, sobre o passo que está a decorrer e a razão.
- **Botão `?`** junto de cada termo técnico: o que é, porque importa e um exemplo curto.
- **Antes de decidir:** cada ação do jogador explica o que pode ganhar e o que arrisca.
- **Depois de cada trimestre:** um resumo de três frases sobre o que mudou, quem recebeu e quem perdeu.
- A ajuda pode ser escondida, funciona com teclado e em telemóvel, e nunca tapa os números que explica.
- Os valores citados na ajuda vêm do motor. A ajuda é texto escrito, não um chatbot.

### 2.7 Check a trade: verificar um trade
A parte útil fora do jogo: "posso fazer este trade?".
- A carteira vem de um ficheiro CSV, colada do Excel, ou do exemplo sintético. Nunca sai do computador de quem a usa.
- Os limites, o dinheiro e as classes podem ser mudados.
- Escolhem-se vendas e compras. A app responde sim ou não, com a razão, e mostra cada teste antes e depois, com a fórmula.
- Uma compra não pode quebrar um teste, nem piorar um que já falha. Uma venda é sempre possível, com aviso.
- Mostra os juros perdidos até o loan chegar, para os dias escolhidos.
- É um protótipo com regras simplificadas. Não serve para trades reais, e isso está escrito no ecrã.

### 2.8 A cidade
Na mesa de decisão, cada loan é um edifício. A forma diz o setor, a cor do telhado diz o risco, uma nuvem é uma má notícia e uma bandeira uma boa. Tudo o que o desenho diz está também em palavras, e há uma lista para quem a prefere.

## 3. O negócio modelado

Números ilustrativos em milhões de euros. O dia zero fecha: 400 de financiamento = 396 em loans (400 de par comprados a 99) + 4 de custos iniciais.

| Classe | Montante | Cupão | OC inicial | Trigger OC | Trigger IC |
|---|---:|---:|---:|---:|---:|
| A (AAA) | 248 | Euribor + 1,30% | | | |
| B (AA) | 44 | Euribor + 1,90% | 136,99% (A/B) | 127,0% | 120% |
| C (A) | 24 | Euribor + 2,30% | 126,58% | 118,5% | 110% |
| D (BBB) | 28 | Euribor + 3,30% | 116,28% | 110,5% | 105% |
| E (BB) | 18 | Euribor + 5,75% | 110,50% | 106,0% | |
| Sub Notes | 38 | residual | | | |

- **Teste de reinvestimento:** OC da Classe E de 107,0%, só no período de reinvestimento.
- **Comissões anuais sobre o par:** despesas 0,05%, gestão sénior 0,15%, gestão subordinada 0,35%.
- **Comissão de incentivo:** 20% do residual depois de a equity atingir 12% de IRR.
- **Carteira:** 80 loans, spread médio de 3,75%, floor de Euribor a 0%, cerca de 12 setores, maturidades de 3 a 7 anos.
- **Limites:** 2,5% por emitente, 15% por setor, 7,5% em CCC. Se um limite já está violado, uma troca só é permitida se o mantiver ou melhorar.
- **Qualidade da carteira:** rating médio até 200 (escala própria), margem média de pelo menos 3,60%, vida média até 5,50 anos (menos 0,25 por trimestre) e pelo menos 60 empresas efetivas. Uma compra não pode quebrar um destes limites nem piorar um já quebrado.
- **Contagem de dias:** Act/360. Pagamentos trimestrais.
- **Simplificações:** uma só moeda, sem Classe F, sem refinanciamento e com loans a pagar juros trimestralmente.

## 4. Regras do motor

### 4.1 Cascata de juros
1. Despesas.
2. Comissão de gestão sénior.
3. Juros da Classe A.
4. Juros da Classe B.
5. Testes A/B. Se falham, amortizar A e depois B até cumprir.
6. Classe C: juros correntes, testes, juros diferidos.
7. Classe D: igual.
8. Classe E: juros correntes, teste OC, juros diferidos.
9. Teste de reinvestimento. Se falha, até 50% do que resta compra novos loans.
10. Comissão de gestão subordinada.
11. Equity até à IRR de 12%; depois, 80% equity e 20% gestor.

A ordem exata varia entre negócios. Esta é a nossa, e fica documentada.

- Falhar juros de A ou B é um evento de incumprimento: a sessão termina e a carteira é liquidada por ordem de senioridade.
- C, D e E podem diferir juros. O montante diferido vence juros ao cupão da classe.
- Quando um teste falha, a amortização segue sempre a ordem sequencial desde a Classe A.

### 4.2 Cascata de capital
1. Cobrir faltas nos pontos 1 a 4 da cascata de juros.
2. Curar os testes de cobertura que continuem a falhar.
3. No período de reinvestimento: comprar loans ou manter em caixa.
4. Na amortização: pagar A, B, C, D e E por ordem; o resto vai para a equity.

### 4.3 Testes
- **OC de uma classe** = par ajustado / (capital dessa classe e das superiores, incluindo juros diferidos).
- **Par ajustado** = par dos loans em cumprimento + caixa de capital + loans em default ao menor entre valor de mercado e recuperação esperada. O excesso de CCC acima de 7,5% conta a valor de mercado. Loans comprados com grande desconto (abaixo de 80) contam ao preço de compra.
- **IC de uma classe** = (juros recebidos − despesas − comissão sénior) / juros correntes dessa classe e das superiores.

### 4.4 Quanto é preciso amortizar
Com par ajustado `N`, dívida `D` e trigger `t`, a cura depende da origem do dinheiro:

- **Com juros**, que não estão em `N`: `x = D − N/t`
- **Com capital**, que já está em `N`: `x = (t·D − N) / (t − 1)`

Exemplo para teste, com N = 360, D = 292 e t = 1,27: são precisos **8,5354** com juros, mas **40,1481** com capital. É o erro mais fácil de cometer neste motor.

### 4.5 Crédito
- Modelo de limiares de um fator: `X = √ρ·M + √(1−ρ)·ε`. Os limiares vêm de uma matriz de transição trimestral ilustrativa, por isso o mesmo modelo gera mudanças de rating e defaults.
- Os cenários deslocam a média de `M`: Base, Recession, Severe. Mostrar sempre a taxa de default que resulta de cada um.
- A recuperação tem média de 65%, piora quando `M` é mau e chega em dinheiro 4 trimestres depois.
- `ρ` é correlação de ativos, não de defaults. A interface não pode confundir as duas.
- Prepayments com taxa anual por cenário.
- Preços: função do rating, do spread de mercado do cenário e da vida restante, com diferença entre compra e venda.
- Os choques são sorteados à partida por emitente e trimestre, incluindo os dos loans oferecidos. Assim, uma decisão não altera a sorte de outros emitentes.

### 4.6 Liquidação: a parte que quase ninguém modela
- Um loan comprado não rende logo para o CLO. Cada compra tem um atraso, que depende de ser par ou distressed, do tipo de contraparte e do estado do KYC.
- Alvos de partida: T+10 para par e T+20 para distressed, em dias úteis, confirmados em fontes públicas.
- O motor mede o juro perdido e a delayed compensation, e mostra o custo total para a equity no relatório final.
- A regra da delayed compensation e um exemplo numérico estão em `docs/ASSUMPTIONS.md` (regra 18). O autor delegou-a no Claude, que a escreveu a partir de documentação pública.
- As distribuições de atraso são opinião de especialista, identificadas como tal, nunca dados de um empregador.

### 4.7 Interface do motor
```python
state = new_deal(seed, scenario, params)
result = step(state, actions)   # novo estado, pagamentos, testes, eventos
```

`step` não altera o estado que recebe. O gestor automático usa a mesma interface, `policy(state) -> actions`, e só vê a informação que o jogador vê.

## 5. Como se prova que está certo

**Caso à mão.** Antes da Fase 1, o Claude Code constrói em Excel um CLO mínimo: 3 classes, 4 trimestres, um default e um teste que falha. O motor tem de o reproduzir ao cêntimo. O Excel fica no repositório. Como o mesmo autor faz o Excel e o motor, um erro de interpretação pode repetir-se nos dois; por isso, o motor tem também de reproduzir os valores do primeiro trimestre abaixo, e a revisão por um profissional na Fase 5 é indispensável.

**Valores do primeiro trimestre**, com 91 dias, Euribor de 2%, sem defaults e todos os loans liquidados:

| Rubrica | M€ |
|---|---:|
| Juros recebidos | 5,8139 |
| Despesas e comissão sénior | 0,2022 |
| Juros das classes A a E | 3,4911 |
| Comissão subordinada | 0,3539 |
| Residual para a equity | 1,7667 |

IC resultante: A/B 224,2%, C 203,1%, D 178,8%.

**Propriedades que têm de valer sempre** (`hypothesis`):
- O dinheiro que entra é igual ao que sai mais a variação de caixa.
- Nenhum saldo ou pagamento é negativo.
- Uma classe não recebe capital na amortização antes de as superiores estarem pagas.
- Depois de uma cura completa, o teste fica exatamente no trigger.
- Com `ρ = 0` e muitos caminhos, a taxa de default simulada aproxima-se da teórica.
- A mesma seed e as mesmas decisões dão o mesmo resultado em Python e no browser.

## 6. Fases

| Fase | Entrega | Critério de saída |
|---|---|---|
| 0. Base | Repositório, testes automáticos, Excel do caso à mão, prova de que o motor corre no browser | Uma função Python chamada a partir da página publicada |
| 1. Motor | Carteira, cascata, testes OC/IC, registo de pagamentos | Caso à mão ao cêntimo e propriedades a passar |
| 2. Cascade | Animação e painel Why? com cenários fixos. **Primeira versão pública** | Alguém de fora da área explica o que viu após 90 segundos |
| 3. Seat | Crédito, mercado, liquidação, decisões, gestor automático, relatório | Uma sessão completa em cerca de 10 minutos; nenhuma estratégia trivial ganha sempre |
| 4. Check a trade | Verificador de trades (2.7), no lugar do Break It | Para a mesma carteira, dá exatamente os mesmos testes que o jogo |
| 5. Publicação | README, metodologia, vídeo curto | Um profissional de crédito reviu e as críticas foram tratadas |

As fases 0 a 2 já são um projeto apresentável. Se o tempo apertar, publica-se aí.

**Extra, só depois da Fase 5:** deixar agentes de IA jogarem pela interface `policy` e compará-los com humanos e com o gestor automático nas mesmas seeds.

### Monte Carlo (só se o Break It for retomado)
- Os resultados pesados são calculados offline e guardados; o browser só corre simulações pequenas.
- Por classe: probabilidade de perda, perda esperada, VaR e Expected Shortfall a 99%, vida média.
- Para a equity: distribuição da IRR. Se perde tudo, a IRR é −100%; não se descarta o caso.
- Guardar em SQLite `runs`, `paths`, `tranche_results` e `test_breaches`. Incluir consultas com CTEs e window functions que respondam a perguntas reais, como que teste falha primeiro e quanto tempo antes da perda.

## 7. Estrutura

```text
managers-seat/
├── CLAUDE.md
├── SPEC.md
├── README.md
├── engine/          # deal, coverage, waterfall, metrics, rules, examples, credit, settlement, policy
├── tests/           # inclui golden/ com o Excel do caso à mão
├── research/        # Monte Carlo offline, schema.sql, queries.sql
├── web/             # React; sem lógica financeira
└── docs/            # ASSUMPTIONS, DECISIONS, METHODOLOGY
```

## 8. Fora do âmbito

Dados de mercado em tempo real, contas de utilizador, várias moedas, modelação fiscal ou jurídica, reprodução de um CLO real, e previsão de defaults com machine learning sobre dados sintéticos.
