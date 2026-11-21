name: senslabs-env-architecture
description: Padroniza a criação e refatoração de backends, frontends, docker-compose e Caddyfile a partir de um contrato modular de variáveis de ambiente (.env / .env.prod). O Agente deve raciocinar sobre o escopo do projeto para incluir apenas os blocos necessários.

# Skill: Sens Labs — Arquitetura de Variáveis de Ambiente

## Objetivo

Garantir que todos os projetos da **Sens Labs** sigam o mesmo contrato de configuração via `.env`. O Agente deve raciocinar de forma **estritamente modular**: inserir variáveis de Gateway de Pagamento, Deploy, Banco de Dados, Segurança (JWT) e E-mail **apenas** se o escopo do projeto atual exigir. Valores sensíveis ou de negócio devem sempre ser movidos para o `.env`.

## Quando Aplicar

* Criar um novo projeto SaaS, API, bot, script, frontend ou serviço.
* Criar/editar arquivos de configuração (`config.py`, `settings.py`, `env.ts`, `docker-compose*.yml`, `Caddyfile`).
* Refatorar código para deploy.
* Adicionar novas regras de negócio, integrações, preços, limites ou parâmetros.

## 1. Contrato Base Dinâmico (Raciocínio Modular)

O Agente deve analisar o projeto e montar o arquivo `.env.example` / `.env.prod` juntando o **Bloco Obrigatório** com os **Blocos Opcionais** aplicáveis. Nunca invente nomes diferentes dos listados abaixo.

### 🔴 Bloco Obrigatório (Sempre incluir)
*(Todo e qualquer script, bot ou API precisa saber seu ambiente.)*
```env
# Tipo de Execução
ENV=production
DEBUG=false
```

### 🛡️ Bloco de Autenticação e Segurança (Incluir APENAS se houver login/auth)
*(Não inclua em bots, webhooks públicos simples ou scripts locais que não lidam com sessões criptografadas.)*
```env
# Segurança & Autenticação
SECRET_KEY=TROQUE_POR_CHAVE_HEX_64_CHARS
JWT_SECRET=TROQUE_POR_OUTRA_CHAVE_HEX_64_CHARS
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

### 🔵 Bloco de Deploy (Incluir se for projeto web/API exposto via Caddy)
```env
# Domínios Públicos
APP_DOMAIN=<app>.senslabs.com.br
API_DOMAIN=api-<app>.senslabs.com.br
ACME_EMAIL=contato@senslabs.com.br
CORS_ORIGINS=https://<app>.senslabs.com.br
```

### 🟢 Bloco de Banco de Dados (Incluir se usar PostgreSQL)
```env
# Banco de Dados (POSTGRESQL)
POSTGRES_USER=postgres
POSTGRES_PASSWORD=TROQUE_POR_SENHA_ALFANUMERICA
POSTGRES_DB=<nome_do_banco>
DATABASE_URL=postgresql+psycopg://postgres:TROQUE_POR_SENHA_ALFANUMERICA@postgres:5432/<nome_do_banco>
```

### 🟡 Bloco de Pagamentos (Incluir se vender/cobrar algo)
```env
# Payments (Mercado Pago / Stripe)
MERCADOPAGO_ACCESS_TOKEN=APP_USR-SEU_TOKEN_DE_PRODUCAO
MERCADOPAGO_PUBLIC_KEY=APP_USR-SUA_PUBLIC_KEY_DE_PRODUCAO
MERCADOPAGO_WEBHOOK_SECRET=SUA_ASSINATURA_SECRETA_DO_WEBHOOK
```

### 🟣 Bloco de E-mail (Incluir se disparar e-mails)
```env
# E-mails automáticos transacionais (BREVO SMTP)
SMTP_HOST=smtp-relay.brevo.com
SMTP_PORT=587
SMTP_TLS=true
SMTP_USER=SEU_LOGIN@smtp-brevo.com
SMTP_PASSWORD=xsmtpsib-SUA_CHAVE_SMTP_DO_BREVO
EMAIL_FROM_NAME=Sens Labs
EMAIL_FROM=contato@senslabs.com.br
```

## 2. Regras Críticas de Negócio e Parametrização

**O Agente SEMPRE DEVE parametrizar regras de negócio para fácil modificação.**

Seja um preço, um limite de rate-limit, uma taxa de margem, tamanho máximo de upload, ou tempo de expiração:

1. **Zero Hardcode:** Nunca deixe esses valores fixos no código (`if amount > 100:`).
2. **Adicione na ENV:** Crie uma variável semântica (ex: `MIN_ORDER_AMOUNT=100`, `MAX_FILE_SIZE_MB=50`) e leia a partir da camada de configuração.
3. **Avise o Usuário:** Ao final da resposta, inclua obrigatoriamente um bloco destacando o que ele precisa adicionar.

> ### 📝 Sugestão de Novas Variáveis para o `.env`
>
> O código utiliza parâmetros alteráveis para as regras de negócio. Adicione ao seu `.env`:
>
> ```env
> NOME_DA_NOVA_VARIAVEL=valor_sugerido # Explicação de quando alterar
> ```

## 3. Implementação no Código (Python / TypeScript)

A classe ou objeto de configuração (`Settings` no Pydantic ou `env` no Zod/TS) deve refletir **apenas** os blocos que foram selecionados para o projeto.

### Exemplo Base Pydantic (FastAPI):

*Adapte removendo o que não for usado pelo projeto.*

```python
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Core (Sempre presente)
    ENV: str = "production"
    DEBUG: bool = False

    # Autenticação (Só inclua se o projeto tiver Auth/Login)
    SECRET_KEY: str | None = None
    JWT_SECRET: str | None = None

    # Domínios (Só inclua se houver deploy web/CORS)
    APP_DOMAIN: str | None = None
    API_DOMAIN: str | None = None
    CORS_ORIGINS: str = ""

    # DB (Só inclua se o projeto usar banco de dados)
    DATABASE_URL: str | None = None

    @property
    def cors_origins_list(self) -> list[str]:
        if not self.CORS_ORIGINS:
            return []
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

@lru_cache
def get_settings() -> Settings:
    return Settings()
```

## 4. Segurança e Deploy

* **Zero interpolação de senhas no `.env`:** Nunca escreva `${POSTGRES_PASSWORD}` dentro de `DATABASE_URL` se o arquivo for lido pelo Docker (gera quebra de auth).
* No serviço `caddy` do `docker-compose`, use as variáveis injetadas se for um projeto web: `${APP_DOMAIN}`, `${API_DOMAIN}`.
* O Agente deve garantir que `.env` e `.env.prod` permaneçam no `.gitignore`.