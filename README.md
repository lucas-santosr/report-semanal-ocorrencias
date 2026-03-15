## ENERGIMP – Report Semanal de Pós Operação

Pipeline em Python para geração automática do **report semanal de ocorrências de pós-operação**, com dados extraídos do **PostgreSQL**, enriquecidos com **narrativas geradas por IA**, publicação em **SharePoint** e notificação no **Microsoft Teams**.

---

### 1. Visão geral da arquitetura

- **`main.py`**: orquestrador do pipeline.
- **`db_connector.py`**: conexão com PostgreSQL e montagem dos eventos.
- **`ai_generator.py`**: geração de narrativas via IA (OpenAI ou Gemini) + fallback baseado em regras.
- **`report_builder.py`**: construção do HTML responsivo/compatível com Outlook/Gmail.
- **`teams_sender.py`**: envio do resumo via Adaptive Card para Microsoft Teams.
- **`sharepoint_uploader.py`**: upload do HTML para SharePoint via Microsoft Graph.
- **`email_sender.py`**: módulo SMTP (mantido no projeto, envio desativado no pipeline atual).
- **`config.py`**: centraliza todas as configurações (BD, IA, SMTP, relatório).
- **`scheduler.py`**: agendador para execução automática semanal.

Fonte de dados **única**: banco PostgreSQL (nenhum fluxo com Excel é mais suportado).

---

### 2. Pré‑requisitos

- **Python** 3.10+ (recomendado).
- Acesso à rede onde o banco PostgreSQL e os endpoints Microsoft estejam acessíveis.
- Credenciais de:
  - Banco de dados (usuário de leitura).
  - Provedor de IA (OpenAI ou Google Gemini), se for usar IA.
  - Microsoft Teams (Incoming Webhook).
  - Microsoft Graph (Azure AD / Entra ID) para upload no SharePoint.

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
OPENAI_MODEL=gpt-4.1

GEMINI_API_KEY=chave_gemini_aqui
GEMINI_MODEL=gemini-2.0-flash

# Cache / deduplicação de narrativas (recomendado habilitado)
AI_CACHE_ENABLED=true
AI_CACHE_PATH=.cache/ai_narrativas_cache.json
AI_CACHE_MAX_ITEMS=2000

# Teams
TEAMS_WEBHOOK_URL=https://...webhook.office.com/.../IncomingWebhook/...

# SharePoint / Microsoft Graph (Application Permission)
MS_TENANT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
MS_CLIENT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
MS_CLIENT_SECRET=seu_client_secret
SHAREPOINT_SITE=https://suaempresa.sharepoint.com/sites/SeuSite
SHAREPOINT_FOLDER_PATH=Pasta/Relatorios

# SMTP (opcional, envio de e-mail está desativado no pipeline atual)
SMTP_HOST=smtp.office365.com
SMTP_PORT=587
SMTP_USER=usuario@empresa.com.br
SMTP_PASSWORD=senha_app_ou_oauth
```

> Nunca versione o arquivo `.env`.  
> O projeto também ignora cache local (`.cache/`) e logs (`*.log`, `logs/`).

---

### 5. Fluxo do pipeline

1. **Coleta de dados** (`db_connector.py`)
   - Calcula a janela semanal (últimos `DAYS_BACK` dias, padrão 12).
   - Executa query no schema `EQM_BI_ENERGIMP` e retorna um `DataFrame`.
   - Agrupa registros em uma lista de eventos (cada evento com timeline estruturada).

2. **Geração de narrativas** (`ai_generator.py`)
   - Para cada evento:
     - Monta um prompt detalhado com resumo, causa, proteção, timestamps e timeline.
     - Calcula fingerprint do conteúdo-base e tenta reutilizar narrativa em cache.
     - Chama IA (OpenAI ou Gemini) respeitando regras de estilo e tamanho.
     - Em caso de falha, entra fallback `_narrativa_fallback`.
   - Persiste cache em `.cache/ai_narrativas_cache.json`.

3. **Construção do HTML** (`report_builder.py`)
   - Constrói um HTML 100% baseado em `<table>`, compatível com Gmail/Outlook.
   - Usa paleta de cores por tipo de evento e badges (duração, proteção, etc.).

4. **Publicação no SharePoint** (`sharepoint_uploader.py`)
   - Gera token OAuth2 (client credentials) via Azure AD/Entra ID.
   - Faz upload do HTML e cria link organizacional.

5. **Notificação no Teams** (`teams_sender.py`)
   - Envia Adaptive Card com resumo dos eventos.
   - Inclui botão para abrir o HTML publicado no SharePoint (quando disponível).

6. **Agendamento opcional** (`scheduler.py`)
   - Usa `schedule` para rodar `main.py` automaticamente toda segunda‑feira às 07:00.

---

### 6. Uso básico do pipeline

Dentro do diretório do projeto, com venv ativado:

```bash
python main.py
```

Opções:

- `--dry-run`  
  Gera o HTML e **não publica no SharePoint / não envia no Teams**. Em modo dry‑run:
  - Se você não passar `--save-html`, ele salva automaticamente em:
    - `dist/report_energimp_YYYYMMDD_dN.html` (baseado em `data_fim` e total de eventos).
  - O caminho é exibido no console.

- `--no-ai`  
  Desativa chamadas de IA e usa narrativa por regras (`_narrativa_fallback`).

Exemplos:

```bash
# Execução normal: gera HTML, publica no SharePoint e envia no Teams
python main.py

# Somente gera HTML local (sem SharePoint/Teams)
python main.py --dry-run

# Dry‑run salvando em um caminho específico
python main.py --dry-run --save-html C:\tmp\report_teste.html

# Execução sem IA (fallback por regras)
python main.py --no-ai
```

---

### 7. Testes de geração de HTML (sem SharePoint/Teams)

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
   - Abra o arquivo gerado (`dist/report_energimp_YYYYMMDD_dN.html` ou o caminho que você definiu) no navegador.
   - Valide:
     - Layout geral (cabeçalho, cards de eventos, timeline).
     - Coerência das narrativas.
     - Estatísticas do topo (total de ocorrências, desligamentos, etc.).

> Dica: teste também com `--no-ai` para validar o fallback de narrativa baseada em regras:

```bash
python main.py --dry-run --no-ai
```

---

### 8. Testes de publicação no SharePoint e envio no Teams

> Recomendado testar primeiro em canal de homologação do Teams e pasta de homologação no SharePoint.

1. **Configurar variáveis Microsoft no `.env`**
   - `TEAMS_WEBHOOK_URL`
   - `MS_TENANT_ID`, `MS_CLIENT_ID`, `MS_CLIENT_SECRET`
   - `SHAREPOINT_SITE`, `SHAREPOINT_FOLDER_PATH`

2. **Validar em dry-run (sem integrações externas)**

   ```bash
   python main.py --dry-run
   ```

3. **Execução completa (pipeline)**:

   ```bash
   python main.py
   ```

   - O console mostrará algo como:
     - `☁️ Enviando '...' ao SharePoint...`
     - `✅ SharePoint OK! Link: ...`
     - `✅ Mensagem enviada ao Teams com sucesso!`
   - Valide:
     - Link acessível para a organização.
     - Card renderizado corretamente no Teams.

4. **Erros comuns**:
   - `401/403` no Graph: revisar permissões do app e `admin consent`.
   - `404` no site/pasta: revisar `SHAREPOINT_SITE` e `SHAREPOINT_FOLDER_PATH`.
   - Falha no webhook Teams: validar URL do webhook e política do tenant.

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
  - Nunca commitar chaves privadas (`*id_rsa*`, `*id_ed25519*`, `*.pem`).
  - Usar senhas de app e/ou cofres de segredo quando for para produção.

- **Monitoramento**
  - Revisar periodicamente se o número de eventos e o conteúdo das narrativas fazem sentido.
  - Caso a IA falhe com frequência, verificar limites de uso e chaves.
  - Acompanhar estatísticas do cache da IA (`hits`, `misses`, `novos`) no console.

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

# Gerar HTML local (sem SharePoint/Teams)
python main.py --dry-run

# Gerar HTML + SharePoint + Teams
python main.py

# Gerar sem IA (fallback por regras)
python main.py --no-ai

# Rodar agendado toda segunda às 07:00
python scheduler.py
```

