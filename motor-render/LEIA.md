# Motor de render (motionmaxxing) · cópia dentro da skill
`render.mjs` + `_cdp.mjs` vêm da skill **motionmaxxing** de Tejas Makwana (github.com/Tejashmakwana/motionmaxxing),
licença **Apache 2.0** (`LICENSE` e `NOTICE` nesta pasta — manter sempre junto ao repassar a skill).
Só precisam de Node e do Google Chrome (`CHROME_PATH`). Os scripts da skill usam esta cópia; se ela faltar, caem na
instalação da motionmaxxing em `~/.claude/skills/motionmaxxing/scripts/`. Ao atualizar a motionmaxxing, recopiar os dois arquivos.
Cópia feita em 17/11/2026 (a versão em uso no PC do Alemão, com a mudança de codec qsv).

**Mudanças nossas de 09/12/2026** (não recopiar por cima sem levar junto; o original está em `render.mjs.bak-0912`):
- `render.mjs`: aviso de quadro do vídeo (rVFC) pedido ANTES do seek e conferido pelo mediaTime; só vídeo visível é posicionado
  (~24 % mais rápido em 4K, quadros idênticos); `--blur-so` com `--shutter` borra só os quadros da lista; `--todos-videos` volta ao antigo.
- `_pagina.mjs` (novo): abre o filme no Chrome sem render, para medir a composição (usado pelos dois abaixo).
- `movimento.mjs` (novo): acha os trechos de movimento rápido para o motion blur automático (`render_turbo.py --blur-auto`).
- `../scripts/conferir_regras.mjs` (novo): conferência automática das regras da casa antes da folha.
