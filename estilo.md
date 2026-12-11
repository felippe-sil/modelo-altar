# Modelo Altar · os efeitos e como escrever no comp.js

O vídeo é uma sequência de **blocos**, um por frase, e nunca dois na tela ao mesmo tempo. Cada bloco escolhe um jeito (`m`). O motor (`molde/estilo.js`) cuida do tamanho, da posição longe do rosto, da animação e dos efeitos sonoros. Você escolhe o jeito certo para cada frase e marca o tempo de cada palavra.

**Palavra com tempo:** `palavra@segundo`, com o segundo em que a palavra é dita, tirado do `words.js`. Várias palavras numa linha: `'tome@12.12 a@12.32 sua@12.42'`. Um `_` vira espaço dentro de um pedaço.

## Os jeitos
| código | o que é | quando usar | no comp.js |
|---|---|---|---|
| E1 | **destaque vermelho**: condensada pesada (Anton), brilho vermelho, digitando letra por letra, no peito | a palavra mais forte da frase, uma a cada 2 a 4 s, com a câmera fechada | `{ m: 'dest', w: 'cruz@12.60' }` |
| E2 | **apoio branco colado** no destaque (cerca de 1/3 do tamanho) | as palavras em volta do destaque | `ap: ['antes@..']` em cima, `dp: ['depois@..']` embaixo; duas linhas: `ap: ['linha 1', 'linha 2']` |
| E2-embaixo | antes e depois na mesma linha, logo embaixo do destaque, mesmo tamanho | apoio curto dos dois lados ("E / CRUCIFICAR / O NOSSO EU") | `lay: 'embaixo'` |
| E2-cantos | antes no canto de cima à esquerda, depois no canto de baixo à direita, por cima do destaque | frase com começo e fim compridos em volta da palavra | `lay: 'cantos'` |
| E3 | **corrida**: minúscula branca empilhada em 2 a 4 linhas curtas, cada palavra nasce desfocada | frase sem palavra forte | `{ m: 'corr', l: ['linha 1', 'linha 2'] }` |
| E4 | **pilha**: caixa alta branca pequena empilhada | frase curta de comando ou chamado | `{ m: 'pilha', l: [...] }` |
| E5 | **colchetes**: `>PALAVRA<` vermelho digitando | negação, alerta, repetição | no destaque: `fx: 'col'` |
| E6 | **embaralhado**: símbolos que viram letra | branco na corrida; vermelho no destaque | `{ m: 'emb', l: [...] }` ou `fx: 'emb'` no destaque |
| E6-escada | **escadinha** minúscula na lateral, decifrando em cascata | frase comprida com uma palavra curta no meio | `{ m: 'emb', escada: true, lado: 'dir', l: [...] }` |
| E7 | **preto e branco** de corte a corte | 1 a 3 clímax, 2 a 3 s cada | na opção `pb: [[início, fim], ...]` |
| E8 | **espalhada**: 3 partes em letra pixelada branca, uma em cada lugar (em cima à esquerda, no meio à direita, embaixo à esquerda) | frase de três partes ("dia / após / dia") | `{ m: 'pix', l: ['dia@..', 'após@..', 'dia@..'] }` |
| E9 | **subida**: a própria palavra sobe de baixo muito desfocada (parece uma faixa vermelha) e fica nítida enquanto freia | a palavra mais forte do vídeo, 1 ou 2 vezes | no destaque: `faixa: true` |
| E10 | **espaçada**: frase curta branca com as letras bem abertas e o destaque vermelho grande atrás | refrão, frase de efeito | `{ m: 'esp', l: ['dia@.. após@..'], w: 'dia@..' }` |
| E11 | **tradução**: palavra branca com a tradução em inglês, vermelha e menor embaixo, subindo com mola, cada uma num lugar livre | frase curta de chamado (2 a 3 palavras) | `{ m: 'trad', l: ['nós@..', 'somos@..'], en: ['we', 'are'], pos: [[x, y, 'esq'\|'dir'\|'meio'], ...] }` |
| E12 | **retângulo**: 2 linhas de palavra grande deslocadas, com a frase branca encaixada no espaço que sobra | frase com duas palavras fortes | `{ m: 'caixa', rows: [{ w: '..', fill: ['..'], lado: 'esq' }, { w: '..', fx: 'emb' }] }` |
| peq | **plano aberto**: frase branca pequena no lado vazio e a palavra-chave vermelha um pouco maior colada embaixo | sempre que a câmera estiver aberta (corpo inteiro, palco) | `{ m: 'peq', l: ['..'], w: '..', lado: 'dir', y: 820 }` |
| simples | poucas palavras no meio, um pedaço trocando o outro, sem efeito | poucos momentos, para respirar entre os efeitos | `{ m: 'simp', l: ['pedaço 1', 'pedaço 2'] }` |

## Opções de qualquer bloco
- `lado: 'esq' | 'dir' | 'meio'`. Sem isso, o motor usa o lado vazio, oposto ao rosto.
- `y`: o centro do bloco em px, numa tela de 1080 x 1920.
- `ate`: o segundo em que o bloco some. Sem isso, ele some quando o próximo entra.
- No destaque, `alinha: 'centro' | 'pontas'` força o alinhamento do apoio.
- No retângulo, cada linha aceita `just: true` (a frase enche a largura) e `fx: 'emb'`.

## Opções do vídeo (o último argumento do `RefTeo`)
- `pb: [[37.25, 39.00], ...]`: os trechos em preto e branco, de corte a corte.
- `pbSom: [false, true]`: se cada P&B entra com impacto. O primeiro vai sem.
- `cortes: [2.54, 5.26, ...]`: os cortes de câmera do vídeo (comando K1). Os blocos e o P&B respeitam os cortes.

## Como montar uma boa sequência
- Comece pequeno se o primeiro plano for aberto (`peq`), e use o destaque grande quando a câmera fechar.
- Alterne o grande (destaque, retângulo, espaçada) com o leve (corrida, pilha, escadinha) e, de vez em quando, um simples.
- Reserve a subida (E9) e o P&B (E7) para os 2 ou 3 momentos mais fortes.
- Frase que se repete ganha um jeito diferente a cada vez.
- Veja o `molde/comp-exemplo.js`: um vídeo inteiro escrito com todos os jeitos.

## A fonte e as cores (no topo do `molde/estilo.css`)
- **Destaque:** Anton, vermelho `#FF1E1E`, com brilho vermelho.
- **Branco:** Inter Display Bold, bem apertada (caixa alta -0,09em, minúscula -0,065em). Um anel branco no contorno, um desfoque de 0,9 px e um brilho leve deixam a letra "arredondadinha".
- **Pixelada (E8):** Jersey 10.
- Todas são grátis (licença OFL, em `molde/fonts/`).
