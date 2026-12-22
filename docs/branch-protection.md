# Proteção de branch

Configure `main` em **Settings → Rules → Rulesets** (ou Branch protection rules):

- Exigir pull request antes do merge e pelo menos uma aprovação.
- Exigir que os checks abaixo passem antes do merge:
  - `lint`
  - `unit-tests`
  - `integration-tests`
  - `security-scan`
  - `terraform-plan`
- Exigir resolução das conversas de revisão e bloquear force-push/deleção.
- `quarantine` é intencionalmente não bloqueante e não deve ser check obrigatório.
- Configure o ambiente `production` para exigir aprovador(es); `staging` pode ser automático.

Os nomes são os nomes de job publicados pelo workflow `CI Pull Request`.
