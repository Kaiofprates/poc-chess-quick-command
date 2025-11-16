# Treinador de Defesa Siciliana

O Treinador de Defesa Siciliana é um aplicativo interativo em Streamlit para praticar os padrões da Defesa Siciliana. Ele destaca lances que transpõem para a Siciliana, mantém histórico claro de jogadas e capturas, e oferece uma análise automatizada e sob demanda via IA a partir da sua sequência de lances.

## Por que treinar a Siciliana?

A Defesa Siciliana (1.e4 c5) é uma das respostas mais dinâmicas para 1.e4. Ela cria assimetria desde o primeiro lance, levando a posições ricas em ideias estratégicas e táticas. Este site ajuda você a:
- Reconhecer quando entrar em Siciliana (e2e4 seguido de c7c5).
- Consolidar padrões típicos (controle de d4, estruturas de peões, planos por alas).
- Obter análises em linguagem natural baseadas nos lances jogados.

---

## Principais funcionalidades

- **Destaque de lances candidatos à Siciliana**
  - No primeiro lance das brancas: 1.e2e4 aparece como candidato.
  - Na resposta das pretas após 1.e4: 1...c7c5 aparece como candidato.
  - Em transposições iniciais: se e2e4 já ocorreu e c7c5 for possível, é destacado.
- **Banner contextual**
  - Dicas para jogar 1.e4 no primeiro lance das brancas e responder com 1...c5 se as brancas jogarem e4.
- **Histórico de movimentos e capturas**
  - Histórico de movimentos em UCI (e.g., e2e4, c7c5).
  - Seção de capturas com peça capturada (símbolo) e cor.
- **Botões de cópia**
  - Copiar a lista de lances possíveis (útil para colar em anotações).
  - Copiar o histórico atual de lances.
- **Desfazer lance**
  - Reverte o último lance e atualiza o estado do treino.
- **Análise via IA**
  - Automática: após cada novo lance, a sequência é enviada para análise (quick command).
  - Sob demanda: caixa de texto livre para perguntas ou para colar sequências completas.
  - Exibição do resultado em linguagem natural ("Análise da IA").

---

## Requisitos

- Python 3.10+ recomendado
- Pip para instalar dependências

Dependências do projeto:
- streamlit
- python-chess
- requests

Instalação:
```
pip install -r requirements.txt
```

---

## Como executar

1) Inicie o servidor do Streamlit:
```
streamlit run app.py
```

2) Acesse no navegador:
- Local: http://localhost:8501

Observação: A aplicação pode exibir dicas no topo de acordo com o momento da partida (ex.: “Comece com 1.e4” ou “Responda com 1...c5”).

---

## Fluxo de treino sugerido

1) Comece com 1.e2e4
- O app destaca 1.e2e4 como um lance que pode levar à Siciliana.

2) Resposta das pretas 1...c7c5
- Após 1.e2e4, o app destaca 1...c7c5 como lance de entrada na Siciliana.

3) Continue a partida
- Use os botões de lances legais para jogar. A cada novo lance:
  - O histórico é atualizado.
  - A IA é acionada automaticamente para análise (quando configurada no código).
  - Você pode copiar a lista de lances possíveis ou o histórico.

4) Desfaça quando necessário
- Use “Desfazer lance” para voltar um meio-lance.
- A contagem interna é sincronizada para evitar reanálises indevidas.

5) Consulta livre à IA
- Use a caixa de texto para enviar uma sequência (ex.: “1. e2e4 c7c5 2. Cf3 d6…”) ou uma pergunta.
- Clique “Analisar IA” e aguarde alguns segundos pelo resultado.

---

## Como a análise via IA funciona (resumo técnico)

- **Autenticação**
  - A aplicação obtém um token via client_credentials contra o IDM (Stackspot).
- **Execução**
  - Envia a sequência de lances para um endpoint de quick command (siciliana-analizer).
  - Recebe um execution_id (string pura).
- **Polling**
  - Consulta o callback com o execution_id até o status “COMPLETED”.
  - Mostra a melhor resposta disponível (answer ou result) na seção “Análise da IA”.

Importante:
- No estado atual do código, as credenciais estão definidas no arquivo app.py (AI_REALM, AI_CLIENT_ID, AI_CLIENT_KEY).
- Em produção, recomenda-se mover para variáveis de ambiente (.env + python-dotenv) para maior segurança.

---

## Atalhos e dicas úteis

- **Copiar lances disponíveis**
  - Use o botão “Copiar lances” para exportar a lista de lances legais (um por linha, UCI).
- **Copiar histórico**
  - Use o botão “Copiar” no box do histórico para compartilhar sua sequência atual.
- **Trocar orientação**
  - “Virar tabuleiro” alterna a visualização entre brancas e pretas.

---

## Resolução de problemas

- O app abre e fecha rapidamente (Stopping…)
  - Verifique se não há conflito de porta ou outro processo usando 8501. Tente:
    - Encerrar instâncias anteriores do Streamlit.
    - `streamlit run app.py` novamente.
- Análise via IA não aparece
  - Confirme que as credenciais de IAM (realm, client_id, client_key) estão corretas no app.
  - A API pode retornar erro interno se o agente/quick command não estiver acessível ao seu cliente.
- Acentuação estranha na resposta
  - Em terminais podem aparecer caracteres corrompidos; na UI do app, a acentuação deve renderizar corretamente.

---

## Extensões futuras (roadmap)

- Trocar exibição de UCI por SAN (ex.: “e4” em vez de “e2e4”).
- Adicionar “Refazer lance” e “Desfazer por lance completo”.
- Criar “Treino guiado” com listas de tarefas (objetivos por sessão).
- Parametrizar/alternar agentes de IA e fontes de conhecimento.
- Persistência do histórico por sessão/arquivo PGN.

---

## Créditos

- UI: Streamlit.
- Regras de xadrez: python-chess.
- Integração com IA: Stackspot (IDM + Quick Commands).

---

## Licença

Este projeto é fornecido “como está” exclusivamente para fins educacionais de treino e estudo da Defesa Siciliana. Verifique as licenças das dependências utilizadas.

---

Bom treino! Se quiser, posso:
- Mudar os textos para um tom mais didático.
- Adicionar exemplos de linhas típicas (Najdorf, Dragão, Scheveningen) na sidebar.
- Incluir pequenas tarefas interativas (ex.: “Encontre 3 ideias para as brancas após …c5”).
