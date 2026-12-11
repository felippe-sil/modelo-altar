/* comp.js · os blocos de legenda DESTE vídeo (ver estilo.md e comp-exemplo.js). Vazio até ter o words.js. */
const DUR = window.DUR, SHOTS = window.SHOTS, MEDIA = window.MEDIA || 'media';
const M = Motion.film({ fps: 30, duration: DUR, width: 1080, height: 1920, clock: 'smooth' });
const main = document.getElementById('main'), flash = document.getElementById('flash');
Cortes(M, SHOTS, { tipo: 'seco', main, flash, media: MEDIA });
document.querySelectorAll('.shot .shade').forEach(e => e.remove());

const BLOCOS = [
];

RefTeo(M, main, BLOCOS, { pb: [], pbSom: [], cortes: [] });
