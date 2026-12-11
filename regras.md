# Regras do Modelo Altar (nunca violar)

Cada regra nasceu de uma correção real. O motivo vem junto para você saber o que proteger quando aparecer um caso novo.

## Antes de entregar qualquer coisa
- **Folha de quadros antes de qualquer vídeo**, e esperar o ok. Prévia em 720p só depois do ok da folha, e o 4K só depois do ok da prévia. "Ficou bom" depois de um ajuste não é ok para o 4K: pergunte.
- **Sempre dizer que você não ouviu o áudio.** Confira o som pelos números (mix e inspeção), nunca diga que "soa bem".
- **Cor original do vídeo.** Não copie a cor de nenhuma referência. O modelo é a legenda e os efeitos, não a cena.

## Corte
- **Todo trecho começa na fala**, sem respiro antes. Pausa maior que 0,3 s, repetição e começo errado saem.
- 30 a 60 s com o trecho mais forte. Se o vídeo já veio cortado, use inteiro.

## Legenda
- **Sem vírgula e sem ponto** (o `sem-pontuacao.js` limpa). "?" e "!" ficam.
- **No tempo exato da fala.** Cada palavra entra quando é dita (tempos do `words.js`, já acertados pela energia da voz). Uma frase por vez na tela, e a frase some no fim.
- **Letras e linhas sempre coladas.** A linha pequena encosta na tinta da grande. Entrelinha curta, letras apertadas.
- **Nunca cobrir o rosto.** O texto vai no peito, na barriga ou no espaço vazio ao lado. O `rosto.js` diz onde o rosto está em cada quadro, e a conferência reprova texto em cima dele.
- **Área segura do Instagram:** nada importante nos 10% de cima nem nos 20% de baixo. A conferência mede isso.
- **Plano aberto pede legenda pequena.** Destaque grandão só com a câmera fechada na pessoa. No aberto, a frase vai pequena no lado vazio (para onde a pessoa não está andando), com a palavra-chave vermelha um pouco maior colada embaixo (`m: 'peq'`).
- **Nem tudo é animado.** Na maior parte há efeito, mas em poucos momentos a legenda é simples: frase curta no meio, um pedaço trocando o outro (`m: 'simp'`). Assim não fica legenda animada atrás de legenda animada.
- **Cada efeito no momento certo, nunca todos juntos.** Frase que volta várias vezes ("dia após dia") ganha um efeito diferente a cada vez.

## Destaque e apoio
- **O apoio tem cerca de 1/3 do tamanho do destaque**, nunca minúsculo, e encosta na tinta da palavra grande.
  - Apoio só em cima: centralizado.
  - Apoio em cima e embaixo: começa na primeira letra do destaque e termina na última.
  - Linha de apoio mais larga que 60% do destaque: centralizada, para a frase não pender para um lado.
- **Apoio de uma letra ou de uma palavra curta cresce um pouco.** Uma letra sozinha pequena some.
- **Apoio por cima do destaque só em lugar certo:** nos cantos, com o antes em cima à esquerda e o depois embaixo à direita, cobrindo pouco da palavra. Com apoio curto dos dois lados, os dois vão na mesma linha logo embaixo do destaque, do mesmo tamanho (`lay: 'embaixo'`). Apoio no meio da altura, nos lados, foi reprovado.
- **Destaque curto no meio de frase comprida não funciona** ("e se você NÃO tem feito isso"). Uma frase assim vai em escadinha branca na lateral, decifrando (`m: 'emb', escada: true`).
- **Construir em retângulos:** duas linhas de palavra grande, uma deslocada da outra, com a frase branca encaixada no espaço que sobra (`m: 'caixa'`). O bloco inteiro forma um retângulo.
- **Branco também brilha** (halation), mais leve que o vermelho.

## Efeitos
- **A faixa vermelha (E9) é a própria palavra subindo desfocada, num movimento só.** Não existe faixa separada. A palavra sai de baixo tão desfocada que parece uma faixa e vai ficando nítida enquanto freia. Nunca digitar depois.
- **Preto e branco (E7) de corte a corte**, em 1 a 3 clímax de 2 a 3 s cada. A entrada do primeiro P&B vai sem impacto sonoro (`pbSom: [false, ...]`).
- **A escadinha decifra em cascata**, de cima para baixo, de forma fluida: cada linha começa um pouco depois da de cima.

## Áudio
- Voz limpa e alta, com o final em -14 LUFS (o mix faz isso).
- Efeitos baixos, sem brigar com a voz. Sem música, a não ser que a pessoa mande a dela.

## Máquina
- **Um render por vez.** Dois juntos travam o PC.
