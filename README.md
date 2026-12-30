# 🤖 Chatbot de IA

[![Testes](https://github.com/shoiti26x/chat-bot-ia/actions/workflows/testes.yml/badge.svg)](https://github.com/shoiti26x/chat-bot-ia/actions/workflows/testes.yml)

Chatbot de Inteligência Artificial em **Python**, com interface em **Streamlit** e respostas geradas pelo **Google Gemini**. Ele tem dois modos de uso:

- **🤖 Assistente geral**: conversa sobre qualquer assunto.
- **🎯 Simulador de entrevista**: simula uma entrevista de emprego para a vaga que você digitar, corrige as respostas e dá nota.

> 🚧 Projeto em desenvolvimento contínuo.

---

## 📌 Sobre o projeto

O projeto começou como um chatbot simples (v1.0.0), desenvolvido durante meus estudos de Python, APIs e Inteligência Artificial, e foi evoluindo aos poucos: histórico de conversa, tratamento de erros, respostas em streaming e personalidade configurável.

Com essa base pronta, adicionei o **modo simulador de entrevista**, que criei para treinar para as minhas próprias entrevistas de estágio. Os dois modos usam o mesmo código de conversa. O que muda entre eles é a **mensagem de sistema**, que define como a IA se comporta.

---

## ✨ Funcionalidades

- 🔀 Dois modos de uso, escolhidos na barra lateral
- 🎯 Simulador para qualquer vaga, digitada pelo usuário, com 3 tipos de entrevista: Mista, Técnica e Comportamental (RH)
- 📝 No simulador: nota de 0 a 10, comentários e resposta modelo a cada resposta, e dicas sem entregar a resposta
- 📊 Nota média da entrevista na barra lateral, atualizada a cada resposta avaliada
- 📋 Relatório final da entrevista com um clique: resumo do desempenho, pontos fortes, pontos a melhorar e o que estudar
- 🧠 Histórico da conversa durante a sessão, com limite de mensagens enviadas à IA para manter as respostas rápidas
- ⚡ Respostas em streaming (o texto aparece em tempo real, conforme é gerado)
- 💾 Botão para baixar a conversa em `.txt`, para guardar um treino de entrevista e revisar depois (o arquivo leva a data e a hora no nome, então um treino não substitui o outro) e, no simulador, com a nota média no começo
- 🔄 Nova conversa com um clique, ou automaticamente ao trocar o modo, a vaga ou o tipo de entrevista
- ⏳ Aviso de "Pensando..." enquanto a IA não começa a responder
- ⚠️ Mensagem amigável quando a API falha ou responde sem texto, explicando o motivo quando dá para saber (limite de uso atingido, chave recusada ou demora na resposta), com tempo máximo de espera de 90 segundos para o app não ficar travado
- ✏️ Limite de 2000 caracteres por mensagem
- 🔐 Chave da API protegida com `st.secrets`, com aviso explicando como configurar quando ela não existe

---

## 🧠 Como funciona

1. O usuário escolhe o modo na barra lateral e, no simulador, também digita a vaga e escolhe o tipo de entrevista.
2. A função `montar_instrucoes` gera a **mensagem de sistema** de acordo com essas escolhas. Ela é enviada para a IA antes da conversa e não aparece no chat.
3. A cada mensagem, o app envia para a API a mensagem de sistema e **as últimas 10 trocas de mensagens da conversa, mais a pergunta atual**, guardadas em `st.session_state`. É assim que a IA "lembra" do que foi dito antes, já que ela não guarda memória entre as chamadas. O limite evita que conversas longas fiquem lentas e caras, e pode ser ajustado na constante `LIMITE_HISTORICO`. A exceção é o relatório final do simulador, que recebe a entrevista inteira.
4. A resposta da IA chega em pedaços (streaming) e é mostrada na tela conforme é gerada.
5. Se a API demorar mais de 90 segundos, der erro ou responder sem nenhum texto, a mensagem do usuário é tirada do histórico e o app mostra um aviso, para a pessoa poder tentar de novo sem duplicar a pergunta.

---

## 🛠️ Tecnologias utilizadas

| Tecnologia | Utilização |
|---|---|
| Python | Linguagem principal |
| Streamlit | Interface web |
| Google Gemini | Modelo de Inteligência Artificial |
| OpenAI Python SDK | Comunicação com a API do Gemini (formato compatível com a OpenAI) |
| Git e GitHub | Controle de versão e hospedagem do código |

---

## 🚀 Como rodar o projeto

**Pré-requisitos:** Python 3.10 ou mais recente, Git e uma chave gratuita da API do Gemini.

**1. Clone o repositório**

```bash
git clone https://github.com/shoiti26x/chat-bot-ia.git
cd chat-bot-ia
```

**2. Crie e ative um ambiente virtual**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

No Windows, o comando de ativação é `.venv\Scripts\activate`.

**3. Instale as dependências**

```bash
pip install -r requirements.txt
```

**4. Configure a chave da API**

Gere uma chave gratuita no [Google AI Studio](https://aistudio.google.com/apikey) e crie o arquivo `.streamlit/secrets.toml` com o conteúdo:

```toml
GEMINI_API_KEY = "sua-chave-aqui"
```

Esse arquivo está no `.gitignore` e nunca é enviado ao GitHub.

**5. Rode a aplicação**

```bash
streamlit run codigo.py
```

A aplicação abre automaticamente no navegador. No modo simulador, digite a vaga, escolha o tipo de entrevista e escreva **começar**. Depois da primeira resposta avaliada, o botão **Gerar relatório final** aparece na barra lateral.

---

## 🎛️ Personalizando

Os principais ajustes ficam em dois arquivos:

| O que mudar | Onde |
|---|---|
| Como a IA se comporta em cada modo | função `montar_instrucoes`, em `funcoes.py` |
| Quantas mensagens da conversa vão para a IA | constante `LIMITE_HISTORICO`, em `funcoes.py` |
| O que a IA escreve no relatório final | constante `PEDIDO_RELATORIO`, em `funcoes.py` |
| Modelo de IA usado | constante `MODELO`, em `funcoes.py` |
| Tempo máximo de espera pela resposta | `timeout` na criação do cliente `OpenAI`, em `codigo.py` |

Para criar um modo novo, basta acrescentar uma opção na barra lateral e um texto novo em `montar_instrucoes`: a lógica do chat continua a mesma.

---

## 🧪 Testes

As funções que não dependem da interface (`funcoes.py`) têm testes automatizados, escritos com o `unittest`, que já vem com o Python. Para rodar, na pasta do projeto:

```bash
python -m unittest
```

Os testes conferem a mensagem de sistema de cada modo, a leitura da resposta em streaming, o limite do histórico enviado à IA, os avisos de erro, o arquivo baixado e a leitura das notas do simulador.

---

## 📂 Estrutura do projeto

```text
chat-bot-ia/
│
├── .streamlit/
│   ├── config.toml       # tema de cores da interface
│   └── secrets.toml      # chave da API (não versionado)
│
├── tests/
│   └── test_funcoes.py   # testes automatizados
│
├── .gitignore
├── codigo.py             # interface do app (Streamlit)
├── funcoes.py            # constantes e funções do chat, testáveis sem abrir o app
├── requirements.txt      # dependências
└── README.md
```

---

## 🗺️ Próximas melhorias

- [x] Limitar o histórico enviado à IA, para conversas longas não ficarem lentas e caras
- [x] Aviso de carregamento e tempo máximo de espera pela resposta da IA
- [ ] Publicação online no Streamlit Community Cloud
- [x] Nota média da entrevista no simulador
- [x] Relatório final da entrevista no simulador, com os pontos a melhorar
- [ ] Salvar o histórico de entrevistas para acompanhar a evolução
- [ ] Modo de documentos: enviar um PDF e fazer perguntas sobre ele
- [x] Testes automatizados para a lógica do chat e dos modos
