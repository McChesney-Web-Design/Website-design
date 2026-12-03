/* Reuse the library wizard's final validation without a browser form. */
for (const demo of document.querySelectorAll('[data-preview-estimate]')) {
  demo.querySelector('[data-estimate-submit]').addEventListener('click', () => {
    demo.dispatchEvent(new Event('submit', { cancelable: true }));
  });
}
