import { useEffect, useMemo, useState } from "react";
import api from "../api/axios";

// ---- utils ----
const fmtDate = (iso) =>
  iso ? new Date(iso).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" }) : "";

function downloadBlobAsFile(blob, filename = "download.pdf") {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

const toCSV = (rows) => {
  const header = ["id", "title", "issuer", "issueDate", "pdfUrl"];
  const esc = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const lines = rows.map((r) => [r.id, r.title, r.issuer, r.issueDate, r.pdfUrl].map(esc).join(","));
  return [header.join(","), ...lines].join("\n");
};

// ---- Component ----
export default function Credentials() {
  const [useBackend, setUseBackend] = useState(true);
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(useBackend);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");

  // upload form
  const [upTitle, setUpTitle] = useState("");
  const [upIssuer, setUpIssuer] = useState("UNSW Short Courses");
  const [upDate, setUpDate] = useState("");
  const [upFile, setUpFile] = useState(null);

  // generate form
  const [genTitle, setGenTitle] = useState("");
  const [genIssuer, setGenIssuer] = useState("UNSW Short Courses");
  const [genDate, setGenDate] = useState("");
  const [genFilename, setGenFilename] = useState("certificate.pdf");

  useEffect(() => {
    let cancel = false;
    async function load() {
      setError("");
      if (!useBackend) {
        setItems([]);
        setLoading(false);
        return;
      }
      setLoading(true);
      try {
        const res = await api.get("/credentials/");
        if (!cancel) setItems(res.data || []);
      } catch (e) {
        console.error(e);
        if (!cancel) {
          setError("Failed to load from backend. Switched to local demo (empty).");
          setUseBackend(false);
          setItems([]);
        }
      } finally {
        if (!cancel) setLoading(false);
      }
    }
    load();
    return () => { cancel = true; };
  }, [useBackend]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter((c) => {
      const hay = [c.title, c.issuer, c.issueDate, c.pdfUrl].join(" ").toLowerCase();
      return hay.includes(q);
    });
  }, [items, query]);

  // ---- download (blob) ----
  const onDownload = async (id) => {
    try {
      const res = await api.get(`/credentials/${id}/pdf`, {
        responseType: "blob",
      });
      // try to parse filename from Content-Disposition
      let filename = "certificate.pdf";
      const cd = res.headers["content-disposition"] || res.headers["Content-Disposition"];
      if (cd) {
        const m = /filename\*?=(?:UTF-8''|")?([^\";]+)/i.exec(cd);
        if (m && m[1]) filename = decodeURIComponent(m[1].replace(/\"/g, ""));
      }
      downloadBlobAsFile(res.data, filename);
    } catch (e) {
      console.error(e);
      alert("Download failed.");
    }
  };

  const onUpload = async (e) => {
    e.preventDefault();
    if (!upFile || !upTitle) {
      alert("Please fill in Title and choose a PDF.");
      return;
    }
    const form = new FormData();
    form.append("title", upTitle);
    form.append("issuer", upIssuer);
    form.append("issue_date", upDate);
    form.append("file", upFile);
    try {
      await api.post("/credentials/upload", form, { headers: { "Content-Type": "multipart/form-data" } });
      const res = await api.get("/credentials/");
      setItems(res.data || []);
      setUpFile(null); setUpTitle(""); setUpIssuer("UNSW Short Courses"); setUpDate("");
      alert("Uploaded successfully.");
    } catch (err) {
      console.error(err);
      alert("Upload failed.");
    }
  };

  const onGenerate = async (e) => {
    e.preventDefault();
    if (!genTitle) {
      alert("Please enter Title.");
      return;
    }
    const form = new FormData();
    form.append("title", genTitle);
    form.append("issuer", genIssuer);
    form.append("issue_date", genDate);
    form.append("filename", genFilename);
    try {
      await api.post("/credentials/generate", form);
      const res = await api.get("/credentials/");
      setItems(res.data || []);
      setGenTitle(""); setGenIssuer("UNSW Short Courses"); setGenDate(""); setGenFilename("certificate.pdf");
      alert("Generated successfully.");
    } catch (err) {
      console.error(err);
      alert("Generate failed.");
    }
  };

  const downloadCSV = () => {
    const blob = new Blob([toCSV(filtered)], { type: "text/csv" });
    downloadBlobAsFile(blob, "credentials.csv");
  };

  return (
    <div>
      <h2 className="page-title">Credentials</h2>

      <div className="card" style={{ marginBottom: 12, display: "grid", gap: 10, gridTemplateColumns: "1fr auto auto" }}>
        <input
          type="search"
          placeholder="Search by title, issuer, date…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          className="cred-input"
        />
        <button className="btn ghost" onClick={downloadCSV}>Export CSV</button>
        <label style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <span className="muted">Use backend</span>
          <input type="checkbox" checked={useBackend} onChange={(e) => setUseBackend(e.target.checked)} />
        </label>
      </div>

      {error && <div className="card" style={{ padding: 12, marginBottom: 12, color: "#b71c1c" }}>{error}</div>}
      {loading && <div className="card" style={{ padding: 12, marginBottom: 12 }}>Loading…</div>}

      {useBackend && (
        <div className="card" style={{ padding: 12, marginBottom: 12, display: "grid", gap: 12 }}>
          <div style={{ fontWeight: 600 }}>Add certificate</div>
          <form onSubmit={onUpload} style={{ display: "grid", gap: 8 }}>
            <div style={{ display: "grid", gap: 8, gridTemplateColumns: "1fr 1fr 1fr 1fr" }}>
              <input placeholder="Title" value={upTitle} onChange={(e) => setUpTitle(e.target.value)} />
              <input placeholder="Issuer" value={upIssuer} onChange={(e) => setUpIssuer(e.target.value)} />
              <input placeholder="Issue date (YYYY-MM-DD)" value={upDate} onChange={(e) => setUpDate(e.target.value)} />
              <input type="file" accept="application/pdf" onChange={(e) => setUpFile(e.target.files?.[0] || null)} />
            </div>
            <div><button className="btn" type="submit">Upload PDF</button></div>
          </form>

          <form onSubmit={onGenerate} style={{ display: "grid", gap: 8 }}>
            <div style={{ display: "grid", gap: 8, gridTemplateColumns: "1fr 1fr 1fr 1fr" }}>
              <input placeholder="Title" value={genTitle} onChange={(e) => setGenTitle(e.target.value)} />
              <input placeholder="Issuer" value={genIssuer} onChange={(e) => setGenIssuer(e.target.value)} />
              <input placeholder="Issue date (YYYY-MM-DD)" value={genDate} onChange={(e) => setGenDate(e.target.value)} />
              <input placeholder="File name (certificate.pdf)" value={genFilename} onChange={(e) => setGenFilename(e.target.value)} />
            </div>
            <div><button className="btn" type="submit">Generate PDF</button></div>
          </form>
        </div>
      )}

      {!loading && filtered.length === 0 && (
        <div className="card" style={{ color: "#777" }}>No credentials yet.</div>
      )}

      {filtered.map((c) => (
        <article key={c.id} className="cred-card card" style={{ marginBottom: 10 }}>
          <header className="cred-card-head" style={{ display: "flex", justifyContent: "space-between" }}>
            <div>
              <div style={{ fontWeight: 700 }}>{c.title}</div>
              <div className="cred-sub">
                <span>{c.issuer || "UNSW"}</span>
                {c.issueDate ? <> · <time>{fmtDate(c.issueDate)}</time></> : null}
              </div>
            </div>
          </header>
          <footer className="cred-actions" style={{ marginTop: 8 }}>
            <button className="btn" onClick={() => onDownload(c.id)}>Download PDF</button>
          </footer>
        </article>
      ))}
    </div>
  );
}
