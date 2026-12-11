/* EXEMPLO de comp.js do Modelo Altar: um vídeo de 1 minuto escrito com todos os jeitos do estilo.md.
   Os tempos aqui são de mentira. No vídeo de verdade, cada palavra@segundo vem do words.js.
   "dia após dia" volta várias vezes, e cada vez ganha um jeito diferente. */
const DUR = window.DUR, SHOTS = window.SHOTS, MEDIA = window.MEDIA || 'media';
const M = Motion.film({ fps: 30, duration: DUR, width: 1080, height: 1920, clock: 'smooth' });
const main = document.getElementById('main'), flash = document.getElementById('flash');
Cortes(M, SHOTS, { tipo: 'seco', main, flash, media: MEDIA });
document.querySelectorAll('.shot .shade').forEach(e => e.remove());

const BLOCOS = [
  { m: 'peq', l: ['a@0.20 fé@0.55 que@0.80 vence'], w: 'tudo@1.40', lado: 'dir', y: 820 },        // plano aberto: pequeno, no lado vazio
  { m: 'corr', l: ['para@3.30 que@3.42 a@3.56 gente', 'pudesse@3.72 viver@4.18 livre@4.45'] },    // E3 corrida
  { m: 'dest', w: 'dia@5.74 após@6.42 dia@7.14', fx: 'col' },                                      // E5 >colchetes<
  { m: 'pilha', l: ['siga@10.62', 'o@10.85 caminho@11.00'] },                                       // E4 pilha
  { m: 'dest', ap: ['carregue@12.12 a@12.32 sua@12.42'], w: 'fé@12.60', faixa: true },             // E9 subida (a mais forte)
  { m: 'emb', l: ['dia@13.88 após@14.04 dia@14.44'] },                                              // E6 embaralhado
  { m: 'trad', l: ['nós@15.02', 'somos@15.20', 'chamados@16.02'], en: ['we', 'are', 'called'],
    pos: [[150, 450, 'esq'], [930, 990, 'dir'], [150, 1230, 'esq']] },                              // E11 tradução com mola
  { m: 'dest', ap: ['a@16.98'], w: 'lembrar@17.20', dp: ['da@17.74 promessa@17.96'] },             // E1 + E2 (apoio de 1 letra cresce)
  { m: 'pix', l: ['dia@19.38', 'após@20.32', 'dia@21.34'] },                                        // E8 espalhada
  { m: 'emb', escada: true, lado: 'dir', y: 1120, l: ['e@22.64 se@22.86', 'você@23.00 não@23.44', 'tem@23.72 feito@23.88 isso@24.26'] },   // escadinha
  { m: 'caixa', y: 1190, rows: [{ fill: ['essa@25.42 é@25.62 uma', 'das@25.96 razões', 'do@26.98 seu@27.36'], lado: 'esq', w: 'coração@27.66' },
                                { w: 'esfriar@28.32', fx: 'emb' }] },                                // E12 retângulo
  { m: 'simp', l: ['porque@29.68 Jesus@29.76', 'deixou@30.12', 'bem@30.45 claro@30.62'] },         // simples, para respirar
  { m: 'dest', ap: ['vai@33.66 ter@33.86 que@34.02'], w: 'confiar@34.16', dp: ['de@34.52 novo@34.80'] },
  { m: 'esp', l: ['dia@37.64 após@38.16'], w: 'dia@38.86' },                                        // E10 espaçada (dentro do P&B)
  { m: 'corr', l: ['somos@40.32 chamados', 'a@41.40 permanecer@41.54'] },
  { m: 'caixa', rows: [{ w: 'dia@43.14 após@43.32', fx: 'emb' },
                       { w: 'dia@43.76', fx: 'emb', fill: ['e@44.42 seguir@44.56 firmes', 'com@45.62 ele@45.90'], lado: 'dir', just: true }] },
  { m: 'dest', ap: ['e@46.74'], w: 'perseverar@46.92', dp: ['até@47.94 o@48.10 fim@48.30'], lay: 'embaixo' },   // apoio curto dos dois lados
  { m: 'dest', w: 'diariamente@50.58', fx: 'emb' },                                                 // E6 vermelho
  { m: 'simp', l: ['e@51.74 quando@51.96', 'de@52.32 fato@52.60', 'vivemos@52.94 assim@53.60'] },
  { m: 'dest', ap: ['nosso@55.00', 'coração@55.20 é@55.72'], w: 'renovado@55.96', dp: ['pela@57.15 presença', 'de@57.86 Deus@58.00'], lay: 'cantos' },
];

RefTeo(M, main, BLOCOS, {
  pb: [[37.25, 39.00], [48.26, 50.26]], pbSom: [false, true],   // E7: de corte a corte; o 1º sem impacto
  cortes: [2.54, 5.26, 8.93, 12.18, 14.89, 19.19, 21.35, 29.32, 37.25, 39.00, 48.26, 50.26, 51.72, 55.05],   // comando K1
});
