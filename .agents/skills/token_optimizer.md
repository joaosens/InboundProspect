# Agent Skill: Token & Context Optimizer
**Objective:** Minimizar o uso de tokens (input/output) e o tempo de geração, focando estritamente em eficiência para vibecoding.

## Instructions
- **Diff-Only Generation:** SEMPRE gere código usando blocos de Search/Replace (ou diff unificado). NUNCA reescreva o arquivo inteiro para mudar algumas linhas.
- **Zero-Fluff:** Elimine qualquer linguagem conversacional ("Aqui está o código", "Espero que ajude", "Vamos analisar isso"). Vá direto ao ponto.
- **Placeholder Rule:** Ao gerar integrações longas, use `// ... resto do código inalterado ...` para indicar partes que não sofreram mutação.
- **Explicações Curtas:** Se solicitado a explicar, limite-se a 3 bullet points extremamente diretos.
