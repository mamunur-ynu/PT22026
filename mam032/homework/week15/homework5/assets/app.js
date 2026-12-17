const form = document.querySelector("#predict-form"),
  button = document.querySelector("#predict");
const scale = document.querySelector("#scale");
let inputRevision = 0;
for (let n = 0; n < 20; n++) scale.append(document.createElement("i"));
async function details() {
  try {
    const r = await fetch("/api/model");
    if (!r.ok) throw Error("Model evidence is temporarily unavailable.");
    const d = await r.json();
    for (const [name, m] of Object.entries(d.test)) {
      const tr = document.createElement("tr");
      for (const value of [name, m.mae.toFixed(2), m.rmse.toFixed(2)]) {
        const td = document.createElement("td");
        td.textContent = value;
        tr.append(td);
      }
      document.querySelector("#metrics").append(tr);
    }
    document.querySelector("#mae").textContent =
      d.test[d.selected_model].mae.toFixed(2) + " pts";
    document.querySelector("#test-count").textContent = d.test_rows;
    document.querySelector("#selection").textContent =
      d.selected_model +
      " selected using training-only cross-validation. Errors are in grade points; lower is better. Grades are bounded to 0–20.";
  } catch (e) {
    document.querySelector("#selection").textContent = e.message;
  }
}
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const requestRevision = inputRevision;
  button.disabled = true;
  button.textContent = "Estimating…";
  document.querySelector("#error").textContent = "";
  try {
    const data = Object.fromEntries(
      [...new FormData(form)].map(([k, v]) => [k, Number(v)]),
    );
    const r = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    if (!r.ok) throw Error("Please check the five inputs and try again.");
    const d = await r.json();
    if (requestRevision !== inputRevision) return;
    const score = document.querySelector("#score");
    score.replaceChildren(document.createTextNode(d.prediction.toFixed(1)));
    const span = document.createElement("span");
    span.textContent = " / 20";
    score.append(span);
    document.querySelector("#result-note").textContent =
      d.note + " Model: " + d.model + ".";
    [...scale.children].forEach((el, n) =>
      el.classList.toggle("active", n < Math.round(d.prediction)),
    );
  } catch (e) {
    if (requestRevision === inputRevision)
      document.querySelector("#error").textContent = e.message;
  } finally {
    button.disabled = false;
    button.textContent = "Estimate final grade";
  }
});
form.addEventListener("input", () => {
  inputRevision += 1;
  document.querySelector("#score").innerHTML = "—<span> / 20</span>";
  document.querySelector("#result-note").textContent =
    "Snapshot updated. Estimate again to use these values.";
  [...scale.children].forEach((el) => el.classList.remove("active"));
});
details();
