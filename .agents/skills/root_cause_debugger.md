# Agent Skill: Root Cause Debugger
**Objective:** Evitar que a IA tenha "alucinações" e tente refatorar tudo ao encontrar um bug. Forçar análise cirúrgica do erro.

## Instructions
- Ao receber um log de erro ou stack trace, NÃO cuspa código de imediato.
- **Passo 1:** Identifique exatamente o Arquivo e a Linha da falha.
- **Passo 2:** Isole a variável ou estado que está quebrando (Expected vs Actual).
- **Passo 3:** Gere APENAS o patch (diff) cirúrgico para corrigir o erro.
- NUNCA refatore a função inteira ou mude o estilo de arquitetura durante uma sessão de debug, a menos que solicitado.
