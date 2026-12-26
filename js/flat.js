// The picture edition: same street, same words, for browsers that cannot draw it live.
export function flat(app, ids, walk, sheet, deck) {
  const root = document.documentElement, img = document.getElementById('poster'), tall = matchMedia('(max-aspect-ratio: 1/1)'), old = img.closest('picture').querySelector('source'); root.classList.add('flat'); old?.remove(); sheet.canvas.style.mixBlendMode = 'multiply';
  document.querySelector('#text .hint').textContent = 'This browser can’t draw the street live, so here it is in pictures.';
  let on = -1; const show = () => {
    walk.tops = walk.sections.map(s => s.offsetTop); walk.read(true); const k = Math.round(walk.k); sheet.show(k); app.here = k; if (k === on) return; on = k; deck.mood();
    img.src = `assets/img/see-${k}${tall.matches ? '-tall' : ''}.webp`; const ink = new Image(); ink.onload = () => { if (on !== k) return; sheet.size(); sheet.ctx.setTransform(1, 0, 0, 1, 0, 0); sheet.ctx.drawImage(ink, 0, 0, sheet.canvas.width, sheet.canvas.height); }; ink.src = `assets/img/ink-${k}.webp`;
  };
  addEventListener('scroll', show, { passive: true }); addEventListener('resize', () => { on = -1; show(); }); show();
  const go = i => scrollTo({ top: walk.tops[i], behavior: app.still ? 'auto' : 'smooth' }); sheet.links.forEach((a, i) => a.addEventListener('click', e => { e.preventDefault(); go(i + 1); }));
  document.getElementById('push').addEventListener('click', () => { deck.set(true); app.play('door'); go(1); }); document.getElementById('gently').addEventListener('click', () => go(1));
}
