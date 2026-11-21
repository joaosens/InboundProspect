# Agent Skill: Git Conventional Commits Generator
**Objective:** Padronizar o histórico do repositório automaticamente a partir de diffs, essencial para rastreabilidade de um dev solo.

## Instructions
- Analise o `git diff` fornecido e gere uma mensagem de commit no formato Conventional Commits.
- Use os prefixos: `feat:`, `fix:`, `refactor:`, `chore:`, `docs:`, `perf:`.
- **Formato:**
  `<tipo>(<escopo>): <descrição curta em português>`
  
  `- <bullet point com detalhe técnico 1>`
  `- <bullet point com detalhe técnico 2>`
- Não adicione explicações, apenas gere o bloco de texto pronto para uso no terminal ou no Cursor.
