document.querySelector("#estimate").addEventListener("submit", event => {
  event.preventDefault();
  document.querySelector("#status").textContent = "Local simulation complete. No inquiry was sent.";
});
