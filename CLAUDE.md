# The Manager's Seat

Simulador interativo de um CLO europeu. O utilizador senta-se na cadeira do gestor, toma decisões sobre uma carteira de loans e vê cada euro descer pela cascata de pagamentos.

A especificação completa está em `SPEC.md`. Lê-a antes de planear qualquer fase. Se este ficheiro e a SPEC se contradisserem, para e pergunta.

## O que conta como sucesso

1. Um visitante percebe o que é um CLO em 90 segundos, sem ler documentação.
2. Um profissional clica em qualquer número e vê a fórmula, os inputs e a regra que o produziu.
3. O autor consegue explicar todas as regras financeiras numa entrevista, sem consultar o código.

## Princípios

- **Um só motor.** Toda a lógica financeira vive em Python, em `engine/`. O frontend nunca calcula um valor financeiro; só mostra o que o motor devolve.
- **Correto antes de bonito.** Não se começa a interface sem os testes do motor a passar.
- **Tudo é rastreável.** Cada pagamento gera um registo com origem, destino, montante, regra e inputs.
- **Tudo é reproduzível.** A mesma seed e as mesmas decisões dão sempre o mesmo resultado.
- **Simplificar às claras.** Cada simplificação financeira fica registada em `docs/ASSUMPTIONS.md`.

## Stack

- Motor: Python 3.12+, `numpy` e biblioteca padrão. Sem `scipy`, para o motor ser leve no browser. Usar `statistics.NormalDist` e uma IRR própria por bisseção.
- Testes: `pytest` e `hypothesis`.
- Web: Vite, React e TypeScript. O motor corre no browser com Pyodide, dentro de um Web Worker. Animação da cascata em Canvas ou SVG.
- Dados: SQLite para guardar e analisar simulações offline; JSON para o que a app carrega.
- Publicação: site estático, sem servidor nem contas de utilizador.

Não acrescentes dependências sem explicar porquê e pedir confirmação.

## Forma de trabalhar

- Trabalha uma fase da SPEC de cada vez. Apresenta um plano curto e espera pela aprovação antes de escrever código.
- Não avances de fase sem cumprir o critério de saída.
- Escreve primeiro o teste de cada regra financeira, depois a regra.
- Nunca mudes um valor esperado num teste só para ele passar. Explica a divergência e pergunta.
- Se uma regra de um CLO for ambígua, escolhe a prática de mercado mais simples, regista-a em `docs/ASSUMPTIONS.md` como decisão do Claude e explica-a em linguagem simples. Pergunta ao autor só o que for simples ou depender da opinião dele.
- Commits pequenos, com mensagem em inglês.
- No fim de cada fase, regista em `docs/DECISIONS.md` as decisões tomadas e o motivo, e explica ao autor em linguagem simples o que foi construído. As perguntas de entrevista só se fazem se o autor as pedir.

## Limites

- Só dados sintéticos ou públicos. Nunca dados, nomes de clientes, processos internos ou ecrãs de um empregador.
- Emitentes, gestores e bancos são fictícios.
- Não copies matrizes de transição ou metodologias proprietárias de agências de rating. Os parâmetros são ilustrativos e assumidos como tal.
- A app indica de forma visível que é educativa e não é aconselhamento de investimento.
- Nada de chatbot dentro da app.

## Língua

- Conversa com o autor: português europeu.
- Código, interface, README e documentação pública: inglês.

## Comandos

Na raiz:

- Instalar o motor: `uv sync`
- Testar o motor: `uv run pytest`

Em `web/`:

- Instalar: `npm ci`
- Correr: `npm run dev` (http://localhost:5173)
- Paridade entre Python e Pyodide: `npm run parity`
- Construir: `npm run build`

Publicar: push para `main`. O GitHub Actions testa e, se passar, publica no GitHub Pages.

A versão do `numpy` em `pyproject.toml` tem de ser a que vem com o `pyodide` de `web/package.json`. Atualizam-se em conjunto.
