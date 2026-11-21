# PLAN.md - Motor de Conteúdo Code-Driven (Inbound)

## 🎯 Objetivo

Construir uma "Agência de Marketing Local" 100% autônoma. Este sistema rodará na máquina local (MX Linux) e será responsável por gerar tráfego orgânico para os SaaS da Sens Labs. O motor deve extrair dados reais de produção (via túnel SSH seguro), gerar *copy* com IA, renderizar peças visuais de alta conversão usando templates HTML/Tailwind e publicar automaticamente no Instagram via Meta Graph API.

O objetivo final é fazer com que os leads vejam os resultados reais dos SaaS (Prova Social) no Instagram e entrem no funil de vendas (caíndo no bot de prospecção da VPS) sem que o fundador precise abrir editores de imagem ou redes sociais.

## ⚠️ Regras Específicas do Projeto (Completam o AGENTS.md)

1. **Gargalo Zero na Nuvem:** Este motor **NÃO** deve ser feito para rodar no Docker da VPS. A renderização de páginas web (Playwright/Puppeteer) consome muita memória. O script Python foi desenhado para rodar localmente e utilizar a CPU/RAM da máquina física do usuário.
2. **Design System "Code-First":** Nada de ferramentas de design complexas. Os posts (Feed 1080x1080 e Stories 1080x1920) devem ser desenhados puramente em HTML + Tailwind CSS (via CDN para facilitar). O Python apenas injetará os textos variáveis (usando Jinja2 ou substituição simples) nesses templates.
3. **Ponte de Dados Segura (Acesso Read-Only):** Para criar posts baseados em dados reais (ex: "Hoje o GlosaZero recuperou R$ X"), o sistema se conectará ao PostgreSQL da VPS através do túnel SSH/Tor já existente na máquina local.
4. **Resiliência:** Como rodará via *cron* local, o script deve ter logs robustos e tratar falhas da API do Instagram e da IA (ex: fallback para frases prontas caso a IA falhe).

## 🗺️ Passo a Passo de Execução (Roadmap do Agente)

### Fase 1: O Motor de Renderização (Templates e Playwright)
- [ ] 1. Criar a estrutura da pasta `assets/templates/` com um arquivo base HTML estilizado com Tailwind (Tema Sens Labs: Dark mode, tipografia moderna).
- [ ] 2. Escrever o script Python que utiliza `Playwright` (em modo *headless*) para abrir o template HTML e extrair um screenshot (PNG de alta resolução).
- [ ] 3. Garantir suporte a Viewports dinâmicos (1080x1080 para Feed, 1080x1920 para Stories/Reels).

### Fase 2: O Cérebro (Dados e Copy)
- [ ] 4. Criar o módulo de conexão com o banco de dados (Read-Only via porta do túnel SSH) para extrair as métricas de sucesso (ex: guias recuperadas, orçamentos gerados).
- [ ] 5. Integrar a API de IA (Gemini/Claude) para ler esses dados brutos e cuspir a *copy* da legenda e as frases curtas que irão compor a imagem.
- [ ] 6. Conectar a saída da IA com a injeção no template HTML (Fase 1).

### Fase 3: Distribuição Automática (Meta API)
- [ ] 7. Implementar o serviço cliente para a Meta Graph API (Instagram Content Publishing API).
- [ ] 8. Adicionar a lógica de upload: fazer o POST do arquivo PNG (ou URL temporária, dependendo da exigência da API) junto com a *copy* gerada.
- [ ] 9. Montar o script final (`main.py`) pronto para ser agendado no `cron` do Linux.

### 📝 Contrato de Variáveis Sugerido para o `.env`

O Agente deve incorporar estas variáveis ao arquivo de configuração (sem usar chaves em produção):

```env
# Configurações do Ambiente Local
ENV=development
DEBUG=true

# Ponte de Dados (Túnel Local SSH)
DB_HOST=127.0.0.1
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=senha_do_banco_producao
DB_NAME=senslabs_db

# IA (Copywriter)
GEMINI_API_KEY=sua_chave_aqui

# Meta Graph API (Instagram)
IG_ACCOUNT_ID=id_da_conta_instagram
FB_PAGE_ACCESS_TOKEN=token_de_longa_duracao
META_GRAPH_VERSION=v20.0

# Regras de Negócio
POSTS_PER_DAY=2
DEFAULT_HASHTAGS=#SaaS #AutomacaoB2B #SensLabs
```