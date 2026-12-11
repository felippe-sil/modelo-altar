---
name: modelo-altar
description: Edita vídeo vertical de pregação (ou de qualquer fala forte) no Modelo Altar, uma legenda tipográfica com a palavra principal gigante em vermelho com brilho, apoio branco colado, escadinha que se decifra, tradução em inglês com mola e preto e branco nos clímax. Use quando pedirem para editar um vídeo "no Modelo Altar", quando colarem o prompt do modelo ou quando mandarem um vídeo de pregação para legendar nesse estilo.
---

# Modelo Altar · legenda tipográfica vermelha

Criado pelo Alemão. Esta skill traz **um** modelo de edição completo: o motor de animação, o render, a transcrição, os efeitos sonoros e as regras que ele aprovou vídeo a vídeo. Siga as regras do jeito que estão: elas existem porque o jeito "óbvio" foi testado e reprovado.

## O que ler, e quando
| antes de... | ler |
|---|---|
| qualquer edição | `regras.md` (nunca violar) |
| escrever as legendas | `estilo.md` (cada efeito, quando usar e como escrever no `comp.js`) e `molde/comp-exemplo.js` |
| rodar comandos | a seção **Comandos** abaixo |

`<skill>` = a pasta desta skill (normalmente `%USERPROFILE%\.claude\skills\modelo-altar`). `<pasta>` = a pasta do vídeo da pessoa.

## Primeira vez neste PC
1. Rode o comando **C1**: ele só confere o que existe. Mostre à pessoa o que falta (ffmpeg, Node.js, uv, Google Chrome) e **peça permissão**. Com o sim, rode o **C2**, que instala pelo winget e prepara a transcrição. Depois, peça para fechar e abrir o Claude Code.
2. **Transcrição, escolha da pessoa:**
   - **ElevenLabs** (mais precisa, paga): a chave vai em `<skill>\transcricao\.env` como `ELEVENLABS_API_KEY=...`. Nunca mostre a chave na conversa.
   - **Whisper local** (grátis): roda no PC. Na primeira vez baixa o modelo (~0,5 GB). Só usar depois do sim da pessoa.
3. **Sem placa de vídeo dedicada também funciona:** o render usa o processador. É mais lento: conte uns minutos por minuto de vídeo na prévia e bem mais no final em 4K.

## Fluxo (sempre nesta ordem)
1. **Pasta:** crie `<pasta>\edit\film\` copiando **todo** o conteúdo de `<skill>\molde\`. O vídeo original nunca é alterado.
2. **Transcrever:** rode o **T1** (ou o **T2** para o Whisper). A saída fica em `<pasta>\edit\transcripts\<vídeo>.json`. Código de saída 3 = sem chave: pergunte à pessoa qual das duas opções ela quer.
3. **Escolher o trecho:** 30 a 60 s com a fala mais forte. Começa na primeira palavra, sem respiro, repetição ou pausa maior que 0,3 s. Se o vídeo já veio cortado, use inteiro. Se houver escolha a fazer, mostre o texto escolhido antes de seguir.
4. **Planos e palavras:** preencha o `SEG` do `prep.py` e rode o **E1**. Com o `comp.js` ainda vazio, ele gera os planos (`media\`), as palavras com o tempo da fala (`words.js`), o rosto e uma folha sem legenda.
5. **Cortes:** se o vídeo tem cortes de câmera, ache os tempos com o **K1**. Eles vão em `cortes:` e decidem onde começam e terminam o preto e branco e os blocos.
6. **Escrever o `comp.js`:** os blocos de legenda, seguindo o `estilo.md` e os tempos do `words.js`. Um bloco por frase, e nunca dois na tela.
7. **Esteira até a folha:** rode o **E1** de novo. Ele marca o rosto, põe os efeitos sonoros, mixa o áudio, confere as regras e gera a folha de quadros. FALHA na conferência: corrija o `comp.js` e rode de novo.
8. **Mostrar a folha e ESPERAR o ok.** Nada de vídeo antes do ok. Ajuste pedido: mude o `comp.js` e rode o **E1** de novo.
9. **Prévia 720p:** rode o **E2** depois do ok da folha e mande a prévia.
10. **Final em 4K:** rode o **E3** só quando a pessoa aprovar a prévia. Depois rode a inspeção **I1**: precisa dar zero FALHA, e cada AVISO tem que ser conferido. Diga onde ficou o arquivo.

Sempre diga se você ouviu o áudio ou não (o Claude não ouve: confira pelos números do mix e da inspeção).

## Comandos
Funcionam no Git Bash. No PowerShell, troque `"$S"` por `"<skill>"`. Antes de tudo: `S="<skill>"`.

| código | o que faz | comando |
|---|---|---|
| C1 | confere o PC | `powershell -ExecutionPolicy Bypass -File "$S/scripts/instalar.ps1"` |
| C2 | instala o que falta (só com o sim) | `powershell -ExecutionPolicy Bypass -File "$S/scripts/instalar.ps1" -Instalar` |
| T1 | transcreve (ElevenLabs) | `uv run --project "$S/transcricao" python "$S/transcricao/helpers/transcrever.py" "<vídeo>" --edit-dir "<pasta>/edit"` |
| T2 | transcreve (Whisper local, só com o sim) | `uv run --project "$S/transcricao" --with faster-whisper python "$S/transcricao/helpers/transcrever.py" "<vídeo>" --edit-dir "<pasta>/edit" --local` |
| K1 | acha os cortes do plano | `ffmpeg -i "<pasta>/edit/film/media/s1.mp4" -vf "select='gt(scene,0.3)',showinfo" -f null - 2>&1 \| grep -o "pts_time:[0-9.]*"` (some o início do plano no filme) |
| E1 | esteira até a folha | `uv run -q --project "$S/transcricao" python -I "$S/scripts/esteira.py" "<pasta>/edit/film" --ate folha` |
| E2 | + prévia 720p | `uv run -q --project "$S/transcricao" python -I "$S/scripts/esteira.py" "<pasta>/edit/film" --ate previa` |
| E3 | + final 4K | `uv run -q --project "$S/transcricao" python -I "$S/scripts/esteira.py" "<pasta>/edit/film" --ate 4k --saida "<pasta>/edit/<nome> - editado.mp4"` |
| I1 | inspeção do final | `uv run -q --project "$S/transcricao" --with pillow --with numpy python -I "$S/scripts/inspecao.py" "<final.mp4>" --film "<pasta>/edit/film" --out "<pasta>/edit/_inspecao"` |

- A folha, a conferência e a prévia ficam em `<pasta>\edit\film\_conferencia\`. Mostre as imagens à pessoa.
- A esteira só refaz o que mudou. Para forçar uma etapa, use `--refaz prep,rosto,...`.
- **Um render por vez.** A esteira espera se já tiver outro rodando.
- **Música:** o pacote não traz música. Se a pessoa mandar a dela, rode com `MUSICA_TRILHA="<arquivo>"` (e `MUSICA_INICIO=<s>` para começar de um ponto). Ela fica 14 LU abaixo da voz.
- **Efeitos sonoros:** vem um kit próprio em `sfx\`, gerado por código e livre para usar. Para trocar algum som, ponha os arquivos da pessoa em `sfx\<categoria>\`.
