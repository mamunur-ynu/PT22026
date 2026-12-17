let selected = null,
  requestNumber = 0,
  timer;
const form = document.querySelector("#student-form"),
  dialog = document.querySelector("#student-dialog"),
  removeDialog = document.querySelector("#delete-dialog");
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
    throw Error(d?.detail || "The request could not be completed.");
  }
  return r.status === 204 ? null : r.json();
}
function node(tag, text) {
  const n = document.createElement(tag);
  n.textContent = text;
  return n;
}
async function load() {
  const ticket = ++requestNumber;
  try {
    const d = await api(
      "/students?" +
        new URLSearchParams({ q: document.querySelector("#search").value }),
    );
    if (ticket !== requestNumber) return;
    const rows = document.querySelector("#rows");
    rows.replaceChildren();
    for (const student of d.students) {
      const tr = document.createElement("tr"),
        person = document.createElement("td");
      person.append(node("strong", student.name), node("small", student.email));
      tr.append(
        person,
        node("td", student.student_code),
        node("td", student.program),
        node("td", "Year " + student.study_year),
      );
      const action = node("td", ""),
        button = node("button", "Edit student");
      button.setAttribute("aria-label", "Edit student " + student.name);
      button.addEventListener("click", () => open(student));
      action.append(button);
      tr.append(action);
      rows.append(tr);
    }
    document.querySelector("#total").textContent = d.total + " records";
    document.querySelector("#result-count").textContent =
      "Showing " +
      d.students.length +
      " records" +
      (d.students.length === d.limit ? " (display limit reached)" : "") +
      ".";
    document.querySelector("#health").textContent = "Database connected";
    document.querySelector("#error").textContent = "";
  } catch (e) {
    document.querySelector("#error").textContent = e.message;
    document.querySelector("#health").textContent = "Connection unavailable";
  }
}
function open(student = null) {
  selected = student;
  form.reset();
  document.querySelector("#form-error").textContent = "";
  document.querySelector("#delete").hidden = !student;
  document.querySelector("#dialog-title").textContent = student
    ? "Edit student"
    : "Add a student";
  if (student)
    for (const key of [
      "student_code",
      "name",
      "email",
      "program",
      "study_year",
    ])
      form.elements[key].value = student[key];
  dialog.showModal();
  form.elements.student_code.focus();
}
document.querySelector("#new-student").addEventListener("click", () => open());
for (const id of ["close", "cancel"])
  document
    .querySelector("#" + id)
    .addEventListener("click", () => dialog.close());
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const save = document.querySelector("#save");
  save.disabled = true;
  try {
    const data = Object.fromEntries(new FormData(form));
    data.study_year = Number(data.study_year);
    if (selected) data.version = selected.version;
    await api(selected ? "/students/" + selected.id : "/students", {
      method: selected ? "PUT" : "POST",
      body: JSON.stringify(data),
    });
    dialog.close();
    await load();
  } catch (e) {
    document.querySelector("#form-error").textContent = e.message;
  } finally {
    save.disabled = false;
  }
});
document.querySelector("#delete").addEventListener("click", () => {
  document.querySelector("#delete-error").textContent = "";
  removeDialog.showModal();
});
document
  .querySelector("#keep")
  .addEventListener("click", () => removeDialog.close());
document
  .querySelector("#confirm-delete")
  .addEventListener("click", async () => {
    const b = document.querySelector("#confirm-delete");
    b.disabled = true;
    try {
      await api("/students/" + selected.id + "?version=" + selected.version, {
        method: "DELETE",
      });
      removeDialog.close();
      dialog.close();
      await load();
    } catch (e) {
      document.querySelector("#delete-error").textContent = e.message;
    } finally {
      b.disabled = false;
    }
  });
document.querySelector("#search").addEventListener("input", () => {
  clearTimeout(timer);
  timer = setTimeout(load, 180);
});
load();
