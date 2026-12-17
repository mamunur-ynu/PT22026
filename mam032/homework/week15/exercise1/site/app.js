const menu = document.querySelector("#menu"),
  nav = document.querySelector("#navigation");
menu.addEventListener("click", () => {
  const open = menu.getAttribute("aria-expanded") !== "true";
  menu.setAttribute("aria-expanded", String(open));
  nav.classList.toggle("open", open);
});
for (const link of nav.querySelectorAll("a"))
  link.addEventListener("click", () => {
    nav.classList.remove("open");
    menu.setAttribute("aria-expanded", "false");
  });
const cards = [...document.querySelectorAll("[data-category]")];
for (const button of document.querySelectorAll("[data-filter]"))
  button.addEventListener("click", () => {
    for (const b of document.querySelectorAll("[data-filter]"))
      b.setAttribute("aria-pressed", String(b === button));
    let count = 0;
    for (const c of cards) {
      c.hidden =
        button.dataset.filter !== "all" &&
        c.dataset.category !== button.dataset.filter;
      if (!c.hidden) count++;
    }
    document.querySelector("#filter-status").textContent =
      `Showing ${count} projects.`;
  });
document.querySelector("#contact-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const name = document.querySelector("#contact-name").value.trim(),
    message = document.querySelector("#contact-message").value.trim();
  document.querySelector("#draft").textContent =
    name && message
      ? `Draft only — not sent.\nFrom: ${name}\n\n${message}`
      : "Please enter your name and message.";
});
