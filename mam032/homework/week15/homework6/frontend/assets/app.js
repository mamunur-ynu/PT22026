let tasks = [],
  selected = null,
  status = "all",
  requestNumber = 0,
  timer;
const dialog = document.querySelector("#task-dialog"),
  form = document.querySelector("#task-form"),
  deleteDialog = document.querySelector("#delete-dialog");
const label = { todo: "To do", doing: "In progress", done: "Completed" };
async function api(path, options = {}) {
  const r = await fetch("/api" + path, {
    ...options,
    headers: { "Content-Type": "application/json", ...options.headers },
  });
  if (!r.ok) {
    let d;
    try {
      d = await r.json();
    } catch {}
    throw Error(
      typeof d?.detail === "string"
        ? d.detail
        : "Please check the form and try again.",
    );
  }
  return r.status === 204 ? null : r.json();
}
function el(tag, text, cls) {
  const n = document.createElement(tag);
  n.textContent = text;
  if (cls) n.className = cls;
  return n;
}
async function load() {
  const ticket = ++requestNumber;
  document.querySelector("#error").textContent = "";
  try {
    const q = document.querySelector("#search").value;
    const d = await api("/tasks?" + new URLSearchParams({ q, status }));
    if (ticket !== requestNumber) return;
    tasks = d.tasks;
    for (const s of ["todo", "doing", "done"]) {
      document.querySelector("#" + s + "-count").textContent = d.counts[s] || 0;
      const lane = document.querySelector("#" + s);
      lane.replaceChildren();
      const rows = tasks.filter((t) => t.status === s);
      if (!rows.length)
        lane.append(
          el(
            "p",
            status === "all" && !q
              ? "Nothing here yet. Make space for your next step."
              : "No matching tasks.",
            "empty",
          ),
        );
      for (const t of rows) {
        const card = el("article", "", "task");
        const meta = el("div", "", "task-meta");
        meta.append(
          el(
            "span",
            t.priority[0].toUpperCase() + t.priority.slice(1),
            "priority " + t.priority,
          ),
        );
        meta.append(el("span", "#" + t.id));
        card.append(meta, el("h3", t.title));
        if (t.description) card.append(el("p", t.description));
        const bottom = el("div", "", "task-meta");
        bottom.append(
          el("span", t.due_date ? "Due " + t.due_date : "No due date"),
        );
        const edit = el("button", "Edit task");
        edit.setAttribute("aria-label", "Edit task: " + t.title);
        edit.addEventListener("click", () => open(t));
        bottom.append(edit);
        card.append(bottom);
        lane.append(card);
      }
    }
    document.querySelector("#result-summary").textContent =
      `Showing ${tasks.length} task${tasks.length === 1 ? "" : "s"}${tasks.length === d.limit ? " (display limit reached)" : ""}.`;
    document.querySelector("#health").textContent = "Workspace connected";
  } catch (e) {
    if (ticket === requestNumber) {
      document.querySelector("#error").textContent = e.message;
      document.querySelector("#health").textContent = "Connection unavailable";
    }
  }
}
function open(task = null) {
  selected = task;
  form.reset();
  document.querySelector("#dialog-error").textContent = "";
  document.querySelector("#delete-task").hidden = !task;
  document.querySelector("#dialog-title").textContent = task
    ? "Edit task"
    : "Create a task";
  if (task)
    for (const key of [
      "title",
      "description",
      "status",
      "priority",
      "due_date",
    ])
      form.elements[key].value = task[key] || "";
  dialog.showModal();
  form.elements.title.focus();
}
document.querySelector("#new-task").addEventListener("click", () => open());
for (const id of ["cancel", "close-dialog"])
  document
    .querySelector("#" + id)
    .addEventListener("click", () => dialog.close());
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const save = document.querySelector("#save-task");
  save.disabled = true;
  document.querySelector("#dialog-error").textContent = "";
  try {
    const data = Object.fromEntries(new FormData(form));
    data.due_date = data.due_date || null;
    if (selected) data.version = selected.version;
    await api(selected ? "/tasks/" + selected.id : "/tasks", {
      method: selected ? "PUT" : "POST",
      body: JSON.stringify(data),
    });
    dialog.close();
    await load();
  } catch (e) {
    document.querySelector("#dialog-error").textContent = e.message;
  } finally {
    save.disabled = false;
  }
});
document.querySelector("#delete-task").addEventListener("click", () => {
  document.querySelector("#delete-error").textContent = "";
  deleteDialog.showModal();
});
document
  .querySelector("#keep-task")
  .addEventListener("click", () => deleteDialog.close());
document
  .querySelector("#confirm-delete")
  .addEventListener("click", async () => {
    const button = document.querySelector("#confirm-delete");
    button.disabled = true;
    try {
      await api("/tasks/" + selected.id + "?version=" + selected.version, {
        method: "DELETE",
      });
      deleteDialog.close();
      dialog.close();
      await load();
    } catch (e) {
      document.querySelector("#delete-error").textContent = e.message;
    } finally {
      button.disabled = false;
    }
  });
document.querySelector("#search").addEventListener("input", () => {
  clearTimeout(timer);
  timer = setTimeout(load, 180);
});
for (const button of document.querySelectorAll("[data-status]"))
  button.addEventListener("click", () => {
    status = button.dataset.status;
    for (const b of document.querySelectorAll("[data-status]")) {
      b.classList.toggle("active", b === button);
      b.setAttribute("aria-pressed", String(b === button));
    }
    load();
  });
load();
