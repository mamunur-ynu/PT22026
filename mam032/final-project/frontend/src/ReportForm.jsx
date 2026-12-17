import React, { useEffect, useRef, useState } from "react";
import { api } from "./api.js";

const LOCATION_TREE = {
  chenggong: {
    label: "呈贡 Campus (Chenggong)",
    apartments: {
      ziyuan: { label: "梓苑 Ziyuan", buildings: [1, 2, 3, 4] },
      nanyuan: { label: "楠苑 Nanyuan", buildings: [1, 2, 3, 4, 5] },
      qiuyuan: { label: "楸苑 Qiuyuan", buildings: [1, 2, 3, 4, 5, 6, 7, 8] },
      huayuan: { label: "桦苑 Huayuan", buildings: [1, 2, 3, 4] },
      guiyuan: { label: "桂苑 Guiyuan", buildings: [1, 2] },
    },
  },
};

const AREA_TYPES = [
  { value: "dormitory", label: "Dormitory" },
  { value: "classroom", label: "Classroom" },
  { value: "office", label: "Office" },
  { value: "laboratory", label: "Laboratory" },
  { value: "public", label: "Public area" },
];

const EMPTY_FORM = {
  title: "",
  description: "",
  campus: "chenggong",
  apartment: "",
  building_no: "",
  room: "",
  area_type: "dormitory",
};

export default function ReportForm({ onSubmitted }) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [busy, setBusy] = useState(false);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState("");
  const [created, setCreated] = useState(null);
  const [duplicates, setDuplicates] = useState({ count: 0, items: [], anonymous: false });
  const dupRef = useRef(null);

  // The warning renders at the top of a long form, while the submit button sits
  // at the bottom. Without scrolling, a blocked submission looks like a dead
  // button, so the alert is brought into view as soon as it appears.
  useEffect(() => {
    if (duplicates.count > 0 && dupRef.current) {
      dupRef.current.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [duplicates.count]);

  const change = (e) => setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }));

  const campusChange = (e) =>
    setForm((prev) => ({ ...prev, campus: e.target.value, apartment: "", building_no: "" }));

  const apartmentChange = (e) =>
    setForm((prev) => ({ ...prev, apartment: e.target.value, building_no: "" }));

  const apartmentOptions = form.campus
    ? Object.entries(LOCATION_TREE[form.campus].apartments)
    : [];
  const buildingOptions =
    form.campus && form.apartment
      ? LOCATION_TREE[form.campus].apartments[form.apartment]?.buildings || []
      : [];

  const payload = () => ({
    title: form.title.trim(),
    description: form.description.trim(),
    campus: form.campus,
    area_type: form.area_type,
    apartment: form.apartment || null,
    building_no: form.building_no ? Number(form.building_no) : null,
    room: form.room.trim(),
  });

  const submit = async (body) => {
    setBusy(true);
    setError("");
    try {
      const ticket = await api.createTicket(body);
      setCreated(ticket);
      setDuplicates({ count: 0, items: [], anonymous: false });
      setForm(EMPTY_FORM);
      onSubmitted?.(ticket);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (checking || busy) return;
    const body = payload();

    if (body.title.length < 3) return setError("Please write a short title.");
    if (body.description.length < 5) return setError("Please describe the problem.");
    if (!body.apartment) return setError("Please pick the apartment / area.");
    if (!body.room) return setError("Room is required.");

    setChecking(true);
    try {
      const found = await api.findDuplicates({
        text: `${body.title} ${body.description}`,
        campus: body.campus,
        apartment: body.apartment,
        buildingNo: body.building_no,
      });
      // The backend answers {duplicates, count, anonymous}; older builds used {items}.
      const list = found?.duplicates || found?.items || [];
      if (list.length > 0) {
        setDuplicates({
          items: list,
          count: found?.count ?? list.length,
          anonymous: Boolean(found?.anonymous),
        });
        return; // wait for the user to confirm with "Submit anyway"
      }
      await submit(body);
    } catch (err) {
      console.warn("duplicate check failed:", err.message);
      await submit(body);
    } finally {
      setChecking(false);
    }
  };

  const submitAnyway = () => submit(payload());

  const disabled = busy || checking;

  return (
    <div className="stack">
      {duplicates.count > 0 && (
        <div className="alert warning" ref={dupRef}>
          <strong>Similar report already exists</strong>
          <p className="muted small">
            {duplicates.anonymous
              ? `${duplicates.count} report(s) with a very similar description were already submitted. The maintenance team may already be handling it.`
              : "These reports look very similar. Please check them before adding a new one."}
          </p>
          {!duplicates.anonymous && (
            <ul className="dup-list">
              {duplicates.items.slice(0, 3).map((item) => (
                <li key={item.id}>
                  <strong>#{item.id}</strong> {item.title}
                  <span className="similarity">
                    {Math.round((item.similarity || 0) * 100)}% match
                  </span>
                  <div className="dup-desc">{item.description}</div>
                </li>
              ))}
            </ul>
          )}
          <div className="dup-actions">
            <button
              type="button"
              className="btn-primary small"
              onClick={submitAnyway}
              disabled={disabled}
            >
              Submit anyway
            </button>
            <button
              type="button"
              className="btn-ghost small"
              onClick={() => setDuplicates({ count: 0, items: [], anonymous: false })}
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {created && (
        <div className="alert success receipt">
          <div className="receipt-head">
            <span className="tick">✓</span>
            <div>
              <strong>Report #{created.id} submitted successfully</strong>
              <p className="muted small">
                A confirmation message is waiting in your notifications.
              </p>
            </div>
          </div>
          <div className="receipt-grid">
            <div>
              <span className="receipt-label">Category</span>
              <strong>
                {created.main_category} / {created.sub_category}
              </strong>
            </div>
            <div>
              <span className="receipt-label">Priority</span>
              <strong className={`priority-text ${created.priority}`}>
                {created.priority?.toUpperCase()}
              </strong>
            </div>
            <div>
              <span className="receipt-label">Expected fix</span>
              <strong>
                within {created.eta_days} working day{created.eta_days > 1 ? "s" : ""}
              </strong>
            </div>
          </div>
          <p className="receipt-note">
            {created.summary || "Our team will review your report shortly."} You can follow
            the status under <em>My reports</em>.
          </p>
        </div>
      )}

      {error && <div className="alert warning" ref={dupRef}>{error}</div>}

      <form className="report-form" onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="title">What is broken?</label>
          <input
            id="title"
            name="title"
            value={form.title}
            onChange={change}
            placeholder="e.g. Lamp in room c209 is not working"
            maxLength={150}
            required
          />
        </div>

        <div className="field">
          <label htmlFor="description">Describe it</label>
          <textarea
            id="description"
            name="description"
            value={form.description}
            onChange={change}
            rows={4}
            placeholder="The lamp flickers and then goes dark. It has been like this for two days."
            required
          />
          <span className="hint">More detail = better AI category and priority.</span>
        </div>

        <div className="field-row">
          <div className="field">
            <label htmlFor="area_type">Area type</label>
            <select id="area_type" name="area_type" value={form.area_type} onChange={change}>
              {AREA_TYPES.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <label htmlFor="campus">Campus</label>
            <select id="campus" value={form.campus} onChange={campusChange} required>
              <option value="">Select campus</option>
              {Object.entries(LOCATION_TREE).map(([key, item]) => (
                <option key={key} value={key}>
                  {item.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="field-row">
          <div className="field">
            <label htmlFor="apartment">Apartment</label>
            <select
              id="apartment"
              value={form.apartment}
              onChange={apartmentChange}
              disabled={!form.campus}
              required
            >
              <option value="">Select apartment</option>
              {apartmentOptions.map(([key, apt]) => (
                <option key={key} value={key}>
                  {apt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <label htmlFor="building_no">Building</label>
            <select
              id="building_no"
              name="building_no"
              value={form.building_no}
              onChange={change}
              disabled={!form.apartment}
            >
              <option value="">Select building</option>
              {buildingOptions.map((num) => (
                <option key={num} value={num}>
                  Building {num}
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <label htmlFor="room">Room</label>
            <input
              id="room"
              name="room"
              value={form.room}
              onChange={change}
              placeholder="c209"
              required
            />
          </div>
        </div>

        <button
          type="submit"
          className="btn-primary"
          disabled={disabled || duplicates.count > 0}
        >
          {checking
            ? "Checking for duplicates..."
            : busy
              ? "Submitting..."
              : duplicates.count > 0
                ? "Resolve the warning above"
                : "Submit report"}
        </button>
        {duplicates.count > 0 && (
          <p className="muted small dup-inline">
            {duplicates.count} similar report{duplicates.count > 1 ? "s" : ""} already
            exist — read the warning above, then choose “Submit anyway” or “Cancel”.
          </p>
        )}
      </form>
    </div>
  );
}
//（注：内容由AI生成）
