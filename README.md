## ENERGIMP – Report Semanal de Pós Operação

Pipeline em Python para geração e envio automático do **report semanal de ocorrências de pós-operação**, com dados extraídos do **PostgreSQL**, enriquecidos com **narrativas geradas por IA** e enviados por **e-mail HTML**.

---

### 1. Visão geral da arquitetura

- **`main.py`**: orquestrador do pipeline.
- **`db_connector.py`**: conexão com PostgreSQL e montagem dos eventos.
- **`ai_generator.py`**: geração de narrativas via IA (OpenAI ou Gemini) + fallback baseado em regras.
- **`report_builder.py`**: construção do HTML responsivo/compatível com Outlook/Gmail.
- **`email_sender.py`**: montagem e envio de e-mails (SMTP).
- **`config.py`**: centraliza todas as configurações (BD, IA, SMTP, relatório).
- **`scheduler.py`**: agendador para execução automática semanal.

Fonte de dados **única**: banco PostgreSQL (nenhum fluxo com Excel é mais suportado).

---

### 2. Pré‑requisitos

- **Python** 3.10+ (recomendado).
- Acesso à rede onde o banco PostgreSQL e o servidor SMTP estejam acessíveis.
- Credenciais de:
  - Banco de dados (usuário de leitura).
  - SMTP (Gmail/Outlook/servidor corporativo).
  - Provedor de IA (OpenAI ou Google Gemini), se for usar IA.

---

### 3. Instalação e ambiente virtual

No diretório do projeto (`energimp_report`):

```bash
python -m venv .venv
.venv\Scripts\activate  # Windows PowerShell

pip install --upgrade pip
pip install -r requirements.txt
```

Se estiver em outro SO, ajuste o comando de ativação do venv conforme o shell/sistema.

---

### 4. Configuração (.env / variáveis de ambiente)

O arquivo `config.py` lê as configurações a partir de variáveis de ambiente (via `python-dotenv`), normalmente definidas em `.env` na raiz do projeto.

Exemplo de `.env`:

```bash
# Banco de dados
DB_HOST=10.51.1.150
DB_PORT=5432
DB_NAME=DB_EQM_BI_ENERGIMP
DB_USER=bi_energimp
DB_PASSWORD=SUASENHA
DB_OPTIONS=-c search_path=EQM_BI_ENERGIMP

# IA (escolher um provedor)
AI_PROVIDER=openai        # ou "gemini"
OPENAI_API_KEY=chave_openai_aqui
OPENAI_MODEL=gpt-4o-mini

GEMINI_API_KEY=chave_gemini_aqui
GEMINI_MODEL=gemini-2.0-flash

# SMTP / E-mail
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=seu_usuario_smtp
SMTP_PASSWORD=sua_senha_ou_senha_app

EMAIL_FROM=Pós Operação <seu.email@empresa.com.br>
EMAIL_TO=lucas.rodrigues@energimp.com.br
# Se quiser múltiplos destinatários: separar por vírgula e ajustar EMAIL_TO em config.py
```

> Nunca versione o arquivo `.env`. Ele já deve estar ignorado no `.gitignore`.

---

### 5. Fluxo do pipeline

1. **Coleta de dados** (`db_connector.py`)
   - Calcula a janela semanal (últimos `DAYS_BACK` dias, padrão 7).
   - Executa query no schema `EQM_BI_ENERGIMP` e retorna um `DataFrame`.
   - Agrupa registros em uma lista de eventos (cada evento com timeline estruturada).

2. **Geração de narrativas** (`ai_generator.py`)
   - Para cada evento:
     - Monta um prompt detalhado com resumo, causa, proteção, timestamps e timeline.
     - Chama IA (OpenAI ou Gemini) respeitando regras de estilo e tamanho.
     - Em caso de falha, entra fallback `_narrativa_fallback`.

3. **Construção do HTML** (`report_builder.py`)
   - Constrói um HTML 100% baseado em `<table>`, compatível com Gmail/Outlook.
   - Usa paleta de cores por tipo de evento e badges (duração, proteção, etc.).

4. **Envio por e-mail** (`email_sender.py`)
   - Monta mensagem `MIMEMultipart` com:
     - Corpo texto simples (fallback).
     - Corpo HTML (principal).
     - Logo inline `cid:logo_energimp` (se o arquivo estiver disponível).
   - Envia via SMTP (TLS na porta 587 por padrão).

5. **Agendamento opcional** (`scheduler.py`)
   - Usa `schedule` para rodar `main.py` automaticamente toda segunda‑feira às 07:00.

---

### 6. Uso básico do pipeline

Dentro do diretório do projeto, com venv ativado:

```bash
python main.py
```

Opções:

- `--dry-run`  
  Gera o HTML e **não envia** e-mail. Em modo dry‑run:
  - Se você não passar `--save-html`, ele salva automaticamente em:
    - `report_energimp_YYYYMMDD.html` (baseado em `data_fim`).
  - O caminho é exibido no console.

Exemplos:

```bash
# Execução normal: gera HTML e envia e-mail
python main.py

# Somente gera HTML e NÃO envia (para validar)
python main.py --dry-run

# Dry‑run salvando em um caminho específico
python main.py --dry-run --save-html C:\tmp\report_teste.html
```

---

### 7. Testes de geração de HTML (sem enviar e-mail)

Passo a passo recomendado:

1. **Ativar ambiente virtual**:

   ```bash
   .venv\Scripts\activate
   ```

2. **Garantir que o acesso ao banco está OK**:

   ```bash
   python db_connector.py
   ```

   - Esse script executa um teste rápido de conexão.
   - Se houver falha, revise as variáveis de BD no `.env`.

3. **Gerar relatório em modo dry‑run**:

   ```bash
   python main.py --dry-run
   ```

   - O console mostrará:
     - Conexão ao banco, número de linhas/eventos.
     - Progresso de geração de narrativas.
     - Caminho do arquivo HTML salvo.

4. **Abrir o HTML no navegador**:
   - Abra o arquivo gerado (`report_energimp_YYYYMMDD.html` ou o caminho que você definiu) no navegador.
   - Valide:
     - Layout geral (cabeçalho, cards de eventos, timeline).
     - Coerência das narrativas.
     - Estatísticas do topo (total de ocorrências, desligamentos, etc.).

> Dica: teste também com `--no-ai` para validar o fallback de narrativa baseada em regras:

```bash
python main.py --dry-run --no-ai
```

---

### 8. Testes de envio de e-mail

> Recomendado testar primeiro com uma **lista reduzida de destinatários** (por exemplo, apenas o seu e‑mail).

1. **Configurar SMTP no `.env`**
   - Ajuste `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`.
   - Ajuste `EMAIL_FROM` e `EMAIL_TO` para um e‑mail de teste.

2. **Opcional: testar somente a montagem do e‑mail**

   Se quiser apenas inspecionar o objeto gerado (sem enviar), você pode:

   - Rodar `main.py` em modo dry‑run e copiar o HTML.
   - Em um REPL Python, chamar manualmente:

   ```python
   from email_sender import montar_email
   from datetime import date

   html = open("report_energimp_YYYYMMDD.html", encoding="utf-8").read()
   msg = montar_email(html, date(2026, 2, 17), date(2026, 2, 24))
   print(msg.as_string()[:2000])  # inspecionar cabeçalhos/trecho do corpo
   ```

3. **Envio completo (pipeline)**:

   ```bash
   python main.py
   ```

   - O console mostrará algo como:
     - `📧 Enviando para: ...`
     - `✅ E-mail enviado com sucesso!`
   - Verifique se chegou na caixa de entrada e o HTML está renderizando corretamente.

4. **Erros comuns**:
   - `SMTPAuthenticationError`: revisar `SMTP_USER` e `SMTP_PASSWORD` (pode exigir “senha de app” no Gmail/Outlook).
   - Erros de TLS/porta: conferir se está usando `SMTP_PORT=587` (TLS) ou 465 (SSL) e ajustar `usar_ssl` em `enviar_email` se necessário.

---

### 9. Execução agendada (scheduler)

Para rodar automaticamente toda segunda‑feira às 07:00, use `scheduler.py`.

```bash
.venv\Scripts\activate
python scheduler.py
```

O script:

- Usa a biblioteca `schedule` para agendar `main.py`.
- Mantém um loop infinito, chamando o pipeline no horário configurado.
- Deve ser executado em uma **VM/servidor** que fique sempre ligado.

> Em ambiente de produção, é recomendável:
> - Configurar logs (stdout → arquivo ou ferramenta de observabilidade).
> - Usar um gerenciador de processos (systemd, NSSM no Windows, etc.).

---

### 10. Boas práticas e manutenção

- **Segurança de credenciais**
  - Nunca commitar `.env`.
  - Usar senhas de app e/ou cofres de segredo quando for para produção.

- **Monitoramento**
  - Revisar periodicamente se o número de eventos e o conteúdo das narrativas fazem sentido.
  - Caso a IA falhe com frequência, verificar limites de uso e chaves.

- **Extensões futuras**
  - Adicionar novos tipos de relatório mudando apenas:
    - Query no `db_connector.py`.
    - Layout no `report_builder.py`.
  - Integrar logs estruturados (por exemplo, `logging` em vez de apenas `print`).

---

### 11. Comandos rápidos (resumo)

```bash
# Instalar dependências
pip install -r requirements.txt

# Testar conexão com o banco
python db_connector.py

# Gerar HTML sem enviar e-mail
python main.py --dry-run

# Gerar HTML e enviar e-mail
python main.py

# Rodar agendado toda segunda às 07:00
python scheduler.py
```

