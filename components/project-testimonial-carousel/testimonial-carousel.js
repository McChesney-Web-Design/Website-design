/* Progressive enhancement: native scrolling and all review text work without JS. */
(() => {
  document.querySelectorAll('[data-review-section]').forEach(section => {
    const track = section.querySelector('.review-carousel');
    const controls = section.querySelector('.review-controls');
    if (!track || !controls || track.children.length < 2) return;
    const [prev, next] = controls.querySelectorAll('button');
    const motion = matchMedia('(prefers-reduced-motion: reduce)');
    const step = () => track.children[1].offsetLeft - track.children[0].offsetLeft;
    /* Keep the button focused at the ends so keyboard users don't lose their position. */
    const toggle = (button, state) => button.setAttribute('aria-disabled', String(state));
    const update = () => {
      toggle(prev, track.scrollLeft < 3);
      toggle(next, track.scrollLeft + track.clientWidth >= track.scrollWidth - 3);
    };
    const go = direction => track.scrollBy({left:direction * step(), behavior:motion.matches ? 'instant' : 'smooth'});
    prev.addEventListener('click', () => { if (prev.getAttribute('aria-disabled') !== 'true') go(-1); });
    next.addEventListener('click', () => { if (next.getAttribute('aria-disabled') !== 'true') go(1); });
    track.addEventListener('scroll', update, {passive:true});
    new ResizeObserver(() => { controls.hidden = track.scrollWidth <= track.clientWidth + 3; update(); }).observe(track);
    update();
  });
})();
