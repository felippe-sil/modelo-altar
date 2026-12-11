# Modelo Altar · legenda tipográfica vermelha para pregação

Uma skill do Claude Code que edita seu vídeo de pregação (ou qualquer fala forte) neste estilo:
- a palavra principal gigante em vermelho, com brilho;
- o apoio branco colado nela;
- uma escadinha que se decifra;
- tradução em inglês com mola;
- preto e branco nos momentos mais fortes.

Criado pelo Alemão.

## Como usar (Windows)
1. Instale o Claude Code: https://claude.com/claude-code (precisa de uma conta paga do Claude).
2. Abra o Claude Code numa pasta qualquer e cole este prompt, trocando o caminho pelo do seu vídeo:

```
Instala a skill deste link na minha pasta de skills (~/.claude/skills/modelo-altar): https://github.com/felippe-sil/modelo-altar
Depois edita este vídeo no Modelo Altar, seguindo a skill: C:\caminho\do\meu\video.mp4
```

3. O Claude confere o seu PC e pede permissão antes de instalar o que falta (ffmpeg, Node.js, uv, Google Chrome). Ele também pergunta como você quer transcrever a fala: com uma chave da ElevenLabs ou com o Whisper, grátis no seu PC.
4. Antes de editar, ele mostra uma folha com os quadros de cada momento para você aprovar. Depois vêm a prévia em 720p e, com o seu ok, o vídeo final em 4K.

Quer mudar alguma coisa? É só falar ("o vermelho mais devagar", "tira o preto e branco do começo").

## O que vem aqui
- `SKILL.md`, `regras.md` e `estilo.md`: como o Claude edita neste modelo.
- `molde/`: o motor da legenda (HTML, CSS e JS) e as fontes grátis.
- `scripts/` e `motor-render/`: a esteira, que monta, confere e renderiza.
- `sfx/`: um kit de efeitos sonoros gerado por código, livre para usar.
- `transcricao/`: a transcrição da fala.

Sem música: se quiser trilha, mande a sua junto com o pedido.

Licenças em `LICENCAS.md`.
