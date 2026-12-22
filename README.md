# CI/CD Platform Lab

Repositório-laboratório executável para praticar CI/CD, DevSecOps, Docker, Terraform e deploy progressivo com FastAPI e PostgreSQL.

## Árvore do projeto

```text
.
├── .github/workflows/       # CI de PR e CD de release
├── app/                     # API FastAPI, configuração, ORM e schemas
├── alembic/versions/        # migração inicial + fases expand/contract
├── deploy/nginx/            # configuração Canary e variantes de promoção/rollback
├── docs/                    # proteção de branch e post-mortem
├── infra/                   # Terraform AWS/LocalStack
├── scripts/canary.ps1       # promoção ou rollback local do Nginx
├── tests/
│   ├── unit/
│   ├── integration/
│   └── quarantine/
├── docker-compose.yml
└── docker-compose.canary.yml
```

## Começar localmente

Requisitos: Docker Desktop com Docker Compose v2 e Python 3.12 para rodar testes/pre-commit no host.

```powershell
docker compose up --build
```

A API fica em `http://localhost:8000`; documentação OpenAPI em `/docs`.
O Compose sobe PostgreSQL, aplica `alembic upgrade head` e inicia a API.

```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/version
Invoke-RestMethod -Method Post -Uri http://localhost:8000/items `
  -ContentType "application/json" -Body '{"name":"exemplo","description":"laboratório"}'
```

Instale os hooks e rode os testes sem banco:

```powershell
python -m pip install -r requirements-dev.txt
pre-commit install
pytest tests/unit -q
```

Os testes de integração usam um PostgreSQL real. Com o Compose em execução, aplique
as migrações e habilite o teste:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://lab:lab@localhost:5432/lab"
$env:RUN_POSTGRES_INTEGRATION = "1"
alembic upgrade head
pytest tests/integration -q
```

## Esteira

```mermaid
flowchart TD
  C[Commit / Pull Request] --> L[lint]
  C --> U[unit-tests]
  C --> I[integration-tests + PostgreSQL]
  C --> S[Secret scan + SAST + SCA/Trivy]
  C --> T[Terraform plan no LocalStack]
  C -. não bloqueante .-> Q[quarantine: flaky tests]
  L --> G{Checks obrigatórios aprovados?}
  U --> G
  I --> G
  S --> G
  T --> G
  G -->|merge em main| B[Build único: imagem marcada com SHA]
  B --> ST[Staging: smoke test da imagem]
  ST --> A{Aprovação do environment production}
  A -->|aprovado| P[OIDC AWS + Terraform apply]
  P --> D[Promoção controlada para produção]
```

## Decisões e controles

- **Cache:** `setup-python` armazena o cache pip baseado no arquivo de dependências;
  BuildKit usa `type=gha` para reaproveitar camadas Docker entre PRs.
- **Build once / deploy anywhere:** o workflow de release publica a imagem uma vez
  com tag SHA. Staging e produção puxam e verificam o mesmo artefato imutável.
- **OIDC:** o job de produção solicita token federado do GitHub e assume uma role
  AWS (`AWS_ROLE_TO_ASSUME`). Não configure `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY`.
- **Terraform:** PRs planejam contra LocalStack sem credenciais AWS. Em produção,
  o estado usa backend S3 remoto e lock nativo; o bucket do estado deve existir
  previamente, com versionamento e acesso restrito.
- **Expand and Contract:** adiciona/backfill `name`, implanta código dual-write e
  depois muda os leitores; a coluna antiga só é removida num deploy posterior.
- **Quarentena:** `tests/quarantine` não faz parte do job obrigatório e o job tem
  `continue-on-error`. Flakiness fica visível, sem impedir merge; não é para esconder
  falhas reproduzíveis.
- **Segurança:** Gitleaks, Semgrep e Trivy examinam segredo, código, dependências,
  configuração e imagem. A imagem é construída com cache e examinada antes do merge.

Status checks e regras de branch detalhados em [docs/branch-protection.md](docs/branch-protection.md).

## GitHub Actions e configuração

`ci-pr.yml` executa jobs paralelos de lint, unitários, integração com service
container PostgreSQL, segurança e Terraform/LocalStack. O plano é comentado no PR.
`cd-release.yml` publica no GHCR, testa o SHA em `staging` e exige aprovação no
environment `production` antes de assumir a role AWS e aplicar Terraform.

Configure no GitHub:

1. Em **Settings → Environments**, crie `staging` e `production`; configure
   required reviewers para `production`.
2. No environment `production`, crie o secret `AWS_ROLE_TO_ASSUME` com o ARN da
   role federada e as variables `AWS_REGION` e `TF_STATE_BUCKET`.
3. Crie previamente o bucket S3 de estado com versionamento, criptografia,
   bloqueio de acesso público e policy mínima. A role OIDC precisa de acesso ao
   estado e às tabelas/buckets Terraform da demo. O state é diferente do bucket
   de artefatos criado pelo módulo.
4. Na trust policy da role, restrinja `token.actions.githubusercontent.com` ao
   audience `sts.amazonaws.com` e ao subject do repositório/branch ou environment
   esperado; não use `*` para o subject.
5. Habilite os checks exigidos em [docs/branch-protection.md](docs/branch-protection.md).

O plano de PR usa `terraform init -backend=false` e recursos descartáveis do
LocalStack. Não é um plano para a AWS. O job de produção inicializa o backend S3,
planeja e aplica após a aprovação. Para um ambiente real, revise IAM, nomes,
retention, estado e estratégia de promoção antes de usar.

## Terraform e LocalStack

Inicie LocalStack com o profile `iac`:

```powershell
docker compose --profile iac up -d localstack
```

Com Terraform 1.10+ instalado, em `infra/`:

```powershell
$env:TF_VAR_use_localstack = "true"
terraform init -backend=false
terraform plan
terraform apply
```

Para destruir os recursos locais:

```powershell
terraform destroy
```

No AWS, use o job OIDC já configurado no workflow e backend S3 existente. Não
rode `terraform apply` na AWS usando state local descartável.

## Canary e rollback locais

O Compose inicia v1 e v2 atrás do Nginx, com distribuição aproximada 90/10:

```powershell
docker compose -f docker-compose.canary.yml up --build -d
1..20 | ForEach-Object { (Invoke-RestMethod http://localhost:8080/version).version }
```

Promova v2 para 100% ou reverta para v1 (0% em v2):

```powershell
.\scripts\canary.ps1 promote-v2
.\scripts\canary.ps1 rollback-v1
```

O balanceamento Nginx é ponderado e estatístico, não uma garantia exata a cada
pequena amostra. Examine `docker compose -f docker-compose.canary.yml logs nginx`
e consulte `/version` em várias requisições.

## Experimentos para quebrar de propósito

1. **Falhar deploy e fazer rollback:** altere temporariamente `APP_VERSION`/o
   healthcheck para provocar falha no smoke test de staging. Observe que produção
   não começa; simule rollback no Nginx local com `.\scripts\canary.ps1 rollback-v1`.
   Reverta a alteração e publique novamente.
2. **Expand and Contract:** com banco descartável, execute `alembic upgrade 0001_create_items`.
   Para a fase expand execute `alembic upgrade 0002_expand_item_name`, faça deploy
   com `DB_EXPAND_CONTRACT_COMPAT=true` (lê `legacy_title`, grava nas duas colunas),
   então troque a aplicação para ler `name` (`DB_EXPAND_CONTRACT_COMPAT=false`).
   Só após retirar todas as instâncias compatíveis rode `alembic upgrade 0003_contract_item_title`.
   Nunca aplique a fase contract enquanto uma instância antiga ainda consulta a coluna removida.
3. **Flaky sem bloquear merge:** rode `pytest tests/quarantine -q` várias vezes.
   O teste intencional falha aleatoriamente; na CI o job fica visível mas não bloqueia.
   Rode `pytest tests/unit tests/integration -q` para confirmar que o gate está separado.
4. **Canary 10% → 100% → 0%:** inicie o Compose Canary; confirme v1/v2 em
   `/version`; `.\scripts\canary.ps1 promote-v2` envia 100% para v2 e
   `.\scripts\canary.ps1 rollback-v1` devolve 100% para v1 (0% v2).

Para rollback de aplicação em ambiente real, mantenha o artefato anterior disponível
e reverta para o SHA anterior; migrações de banco devem permanecer compatíveis com
as versões ainda em execução.

## Incidentes

Use o template curto de post-mortem sem culpa em [docs/post-mortem-template.md](docs/post-mortem-template.md).
