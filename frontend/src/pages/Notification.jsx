import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../api/axios";
import {
  getInbox, setNotificationRead, markAllNotificationsRead, getDeadlines,
  getSupportHistory, submitSupportRequest,
} from "../api/notification";
import "../styles/notification.css";

const PAGE_SIZE = 10;
const SUPPORT_SIZE = 5;
const CATEGORY_LABELS = {
  other: "General feedback",
  course: "Course",
  payment: "Payment",
  credentials: "Credentials",
  technical: "Technical issue",
};

function formatDate(value) {
  if (!value) return "Date unavailable";
  // Date-only deadlines are calendar dates, not UTC instants.
  const dateOnly = /^\d{4}-\d{2}-\d{2}$/.test(value);
  const hasZone = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(value);
  const source = dateOnly ? value + "T00:00:00" : (hasZone ? value : value + "Z");
  const date = new Date(source);
  if (Number.isNaN(date.getTime())) return "Date unavailable";
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium", ...(!dateOnly && { timeStyle: "short" }),
  }).format(date);
}

function money(amount, currency) {
  if (amount === null || amount === undefined || !Number.isFinite(Number(amount))) return "";
  try {
    return new Intl.NumberFormat(undefined, { style: "currency", currency: currency || "AUD" }).format(amount);
  } catch {
    return Number(amount).toFixed(2);
  }
}

function StateNotice({ loading, error, empty, emptyText, retry }) {
  if (loading) return <p className="nc-muted" role="status">Loading…</p>;
  if (error) return <div className="nc-error" role="alert">{error} <button className="nc-quiet" onClick={retry}>Retry</button></div>;
  if (empty) return <p className="nc-empty">{emptyText}</p>;
  return null;
}

function Pagination({ total, offset, size, onChange, label }) {
  if (total <= size) return null;
  return (
    <div className="nc-pagination" aria-label={label}>
      <button className="nc-quiet" disabled={!offset} onClick={() => onChange(Math.max(0, offset - size))}>Previous</button>
      <span>{offset + 1}–{Math.min(total, offset + size)} of {total}</span>
      <button className="nc-quiet" disabled={offset + size >= total} onClick={() => onChange(offset + size)}>Next</button>
    </div>
  );
}

export default function Notification() {
  const [filters, setFilters] = useState({ state: "all", kind: "", q: "" });
  const [offset, setOffset] = useState(0);
  const [inbox, setInbox] = useState({ items: [], total: 0, counts: { all: 0, unread: 0, read: 0 }, types: [] });
  const [inboxLoading, setInboxLoading] = useState(true);
  const [inboxError, setInboxError] = useState("");
  const [actionError, setActionError] = useState("");
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0);

  const [deadlines, setDeadlines] = useState([]);
  const [deadlineLoading, setDeadlineLoading] = useState(true);
  const [deadlineError, setDeadlineError] = useState("");
  const [deadlineRevision, setDeadlineRevision] = useState(0);

  const [courses, setCourses] = useState([]);
  const [form, setForm] = useState({ message: "", category: "other", course_code: "" });
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [history, setHistory] = useState({ items: [], total: 0 });
  const [historyOffset, setHistoryOffset] = useState(0);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState("");
  const [historyRevision, setHistoryRevision] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setInboxLoading(true);
    setInboxError("");
    // Avoid a request per keystroke; stale responses cannot overwrite newer filters.
    const timer = setTimeout(async () => {
      try {
        const data = await getInbox({ ...filters, offset, limit: PAGE_SIZE, signal: controller.signal });
        if (controller.signal.aborted) return;
        if (offset && offset >= data.total) {
          setOffset(Math.max(0, Math.floor((data.total - 1) / PAGE_SIZE) * PAGE_SIZE));
          return;
        }
        setInbox(data);
      } catch {
        if (!controller.signal.aborted) setInboxError("Couldn't load notifications.");
      } finally {
        if (!controller.signal.aborted) setInboxLoading(false);
      }
    }, filters.q ? 250 : 0);
    return () => { clearTimeout(timer); controller.abort(); };
  }, [filters, offset, revision]);

  useEffect(() => {
    const controller = new AbortController();
    setDeadlineLoading(true);
    setDeadlineError("");
    getDeadlines(controller.signal).then(data => {
      if (!controller.signal.aborted) setDeadlines(data);
    }).catch(() => {
      if (!controller.signal.aborted) setDeadlineError("Couldn't load payment deadlines.");
    }).finally(() => {
      if (!controller.signal.aborted) setDeadlineLoading(false);
    });
    return () => controller.abort();
  }, [deadlineRevision]);

  useEffect(() => {
    const controller = new AbortController();
    api.get("/course", { signal: controller.signal }).then(({ data }) => {
      if (!controller.signal.aborted) setCourses(data);
    }).catch(() => {}); // Course selection is optional for general support requests.
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    setHistoryLoading(true);
    setHistoryError("");
    getSupportHistory({ offset: historyOffset, limit: SUPPORT_SIZE, signal: controller.signal }).then(data => {
      if (!controller.signal.aborted) setHistory(data);
    }).catch(() => {
      if (!controller.signal.aborted) setHistoryError("Couldn't load support history.");
    }).finally(() => {
      if (!controller.signal.aborted) setHistoryLoading(false);
    });
    return () => controller.abort();
  }, [historyOffset, historyRevision]);

  const updateFilter = (key, value) => {
    setOffset(0);
    setFilters(previous => ({ ...previous, [key]: value }));
  };

  const changeRead = async (operation) => {
    setBusy(true);
    setActionError("");
    try {
      await operation();
      setRevision(value => value + 1);
    } catch {
      setActionError("Couldn't update notifications. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  const submit = async (event) => {
    event.preventDefault();
    setFormError("");
    setConfirmation("");
    if (!form.message.trim()) {
      setFormError("Please enter a message.");
      return;
    }
    setSubmitting(true);
    try {
      const result = await submitSupportRequest({
        ...form,
        message: form.message.trim(),
        course_code: form.course_code || null,
      });
      setConfirmation(result.message);
      setForm({ message: "", category: "other", course_code: "" });
      setHistoryOffset(0);
      setHistoryRevision(value => value + 1);
      setOffset(0);
      setFilters({ state: "all", kind: "", q: "" });
      setRevision(value => value + 1);
    } catch (error) {
      setFormError(error.message || "Couldn't record the request. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="notification-center">
      <header className="nc-header">
        <div>
          <p className="nc-kicker">YOUR LEARNER SPACE</p>
          <h2 className="page-title">Notifications &amp; Support</h2>
          <p className="nc-muted">Keep up with your courses, payment reminders and support records.</p>
        </div>
        <span className="nc-unread-count">{inboxLoading || inboxError ? "Inbox" : inbox.counts.unread + " unread"}</span>
      </header>

      <div className="nc-grid">
        <section className="nc-card nc-inbox" aria-labelledby="nc-inbox-title">
          <div className="nc-section-head">
            <div><h3 id="nc-inbox-title">Your inbox</h3><p className="nc-muted">Find and manage account alerts.</p></div>
            <button className="nc-quiet" disabled={busy || inboxLoading || !!inboxError || !inbox.counts.unread}
              onClick={() => changeRead(markAllNotificationsRead)}>Mark all read</button>
          </div>
          <div className="nc-tabs" aria-label="Notification state">
            {["all", "unread", "read"].map(state => (
              <button key={state} aria-pressed={filters.state === state}
                onClick={() => updateFilter("state", state)}
                className={filters.state === state ? "nc-tab active" : "nc-tab"}>
                {state[0].toUpperCase() + state.slice(1)} <span>{inbox.counts[state]}</span>
              </button>
            ))}
          </div>
          <div className="nc-filters">
            <label>Search
              <input type="search" placeholder="Title or course code" maxLength={200}
                value={filters.q} onChange={e => updateFilter("q", e.target.value)} />
            </label>
            <label>Category
              <select value={filters.kind} onChange={e => updateFilter("kind", e.target.value)}>
                <option value="">All categories</option>
                {inbox.types.map(type => <option key={type} value={type}>{type}</option>)}
              </select>
            </label>
          </div>
          {actionError && <p className="nc-error" role="alert">{actionError}</p>}
          <StateNotice loading={inboxLoading} error={inboxError}
            empty={!inbox.items.length} emptyText="No notifications match these filters."
            retry={() => setRevision(value => value + 1)} />
          {!inboxLoading && !inboxError && (
            <>
              <ul className="nc-list">
                {inbox.items.map(item => (
                  <li className={"nc-notification" + (item.read ? "" : " unread")} key={item.id}>
                    <div className="nc-notification-main">
                      <div className="nc-meta"><span className="nc-label">{item.type || "other"}</span>
                        {!item.read && <span className="nc-new">Unread</span>}</div>
                      <strong>{item.title}</strong>
                      <time dateTime={item.created_at}>{formatDate(item.created_at)}</time>
                      {item.meta?.course_code && <span className="nc-muted">{item.meta.course_code}</span>}
                    </div>
                    <button className="nc-quiet" disabled={busy}
                      onClick={() => changeRead(() => setNotificationRead(item.id, !item.read))}>
                      {item.read ? "Mark unread" : "Mark read"}
                    </button>
                  </li>
                ))}
              </ul>
              <Pagination total={inbox.total} offset={offset} size={PAGE_SIZE} label="Inbox pages" onChange={setOffset} />
            </>
          )}
        </section>

        <section className="nc-card nc-deadlines" aria-labelledby="nc-deadline-title">
          <div className="nc-section-head">
            <div><h3 id="nc-deadline-title">Payment reminders</h3>
              <p className="nc-muted">Overdue &amp; next 14 days</p></div>
            <Link to="/payment" className="nc-link">Payments →</Link>
          </div>
          <StateNotice loading={deadlineLoading} error={deadlineError} empty={!deadlines.length}
            emptyText="No overdue or upcoming payments." retry={() => setDeadlineRevision(value => value + 1)} />
          {!deadlineLoading && !deadlineError && (
            <ul className="nc-list">
              {deadlines.map(item => (
                <li key={item.payment_id} className="nc-deadline">
                  <span className={"nc-label " + (item.status === "overdue" ? "nc-overdue" : "nc-upcoming")}>
                    {item.status === "overdue" ? "Overdue" : "Upcoming"}
                  </span>
                  <strong>{item.course_code || "Payment"}{item.amount != null && " · " + money(item.amount, item.currency)}</strong>
                  {item.description && <span>{item.description}</span>}
                  <time dateTime={item.due_at}>{formatDate(item.due_date)}</time>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="nc-card" aria-labelledby="nc-support-title">
          <h3 id="nc-support-title">Record a support request</h3>
          <p className="nc-muted">Requests are saved to your account in this demo. They are not sent to UNSW support.</p>
          <form className="nc-form" onSubmit={submit}>
            <div className="nc-filters">
              <label>Topic
                <select value={form.category} onChange={e => setForm({ ...form, category: e.target.value })}>
                  {Object.entries(CATEGORY_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                </select>
              </label>
              <label>Course (optional)
                <select value={form.course_code} onChange={e => setForm({ ...form, course_code: e.target.value })}>
                  <option value="">Not course-specific</option>
                  {courses.map(course => <option key={course.course_code} value={course.course_code}>{course.course_code}</option>)}
                </select>
              </label>
            </div>
            <label>Message
              <textarea required maxLength={2000} rows={5} placeholder="Describe your question or feedback"
                value={form.message} onChange={e => setForm({ ...form, message: e.target.value })} />
            </label>
            <span className="nc-muted nc-length">{form.message.length}/2000</span>
            <button type="submit" disabled={submitting || !form.message.trim()}>{submitting ? "Recording…" : "Record request"}</button>
          </form>
          {formError && <p className="nc-error" role="alert">{formError}</p>}
          {confirmation && <p className="nc-success" role="status">{confirmation}</p>}
        </section>

        <section className="nc-card" aria-labelledby="nc-history-title">
          <h3 id="nc-history-title">Your support history</h3>
          <p className="nc-muted">Local receipts for requests you have recorded.</p>
          <StateNotice loading={historyLoading} error={historyError} empty={!history.items.length}
            emptyText="No requests recorded yet." retry={() => setHistoryRevision(value => value + 1)} />
          {!historyLoading && !historyError && (
            <>
              <ul className="nc-list">
                {history.items.map(receipt => (
                  <li key={receipt.id} className="nc-receipt">
                    <div className="nc-meta"><strong>Request #{receipt.id}</strong><span className="nc-label">Recorded</span></div>
                    <span className="nc-muted">{CATEGORY_LABELS[receipt.category] || receipt.category}{receipt.course_code ? " · " + receipt.course_code : ""}</span>
                    <p>{receipt.message}</p>
                    <time dateTime={receipt.created_at}>{formatDate(receipt.created_at)}</time>
                  </li>
                ))}
              </ul>
              <Pagination total={history.total} offset={historyOffset} size={SUPPORT_SIZE} label="Support history pages" onChange={setHistoryOffset} />
            </>
          )}
        </section>
      </div>
    </div>
  );
}
