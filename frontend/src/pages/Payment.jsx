// src/pages/Payment.jsx
import { useEffect, useState } from "react";
import {
  getPayments,
  getPaymentsByStatus,
  getPaymentsByMethod,
  createPayment,
  updatePaymentStatus,
  deletePayment,
  getPaymentSummary,
} from "../api/payment";

export default function Payment() {
  const [payments, setPayments] = useState([]);
  const [summary, setSummary] = useState({});
  const [statusFilter, setStatusFilter] = useState("All");
  const [methodFilter, setMethodFilter] = useState("All");
  const [loading, setLoading] = useState(true);
  const [rowBusyId, setRowBusyId] = useState(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [errorMsg, setErrorMsg] = useState("");

  const [newPayment, setNewPayment] = useState({
    amount: "",
    currency: "USD",
    payment_method: "Credit Card",
    description: "",
    course_code: "",
  });

  useEffect(() => {
    refreshAll();
  }, [statusFilter, methodFilter]);

  async function refreshAll() {
    setLoading(true);
    setErrorMsg("");
    try {
      await Promise.all([loadPayments(), loadSummary()]);
    } catch (e) {
      console.error(e);
      setErrorMsg("Failed to load data. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  async function loadPayments() {
    let data;
    if (statusFilter === "All" && methodFilter === "All") {
      data = await getPayments();
    } else if (statusFilter !== "All" && methodFilter === "All") {
      data = await getPaymentsByStatus(statusFilter);
    } else if (statusFilter === "All" && methodFilter !== "All") {
      data = await getPaymentsByMethod(methodFilter);
    } else {
      // Both filters applied
      const byStatus = await getPaymentsByStatus(statusFilter);
      data = byStatus.filter((p) => p.payment_method === methodFilter);
    }
    setPayments(data || []);
  }

  async function loadSummary() {
    const s = await getPaymentSummary();
    setSummary(s || {});
  }

  async function handleCreatePayment(e) {
    e.preventDefault();
    setErrorMsg("");
    try {
      const body = {
        ...newPayment,
        amount: Number(newPayment.amount),
      };
      if (!body.amount || body.amount <= 0) {
        setErrorMsg("Amount must be greater than 0.");
        return;
      }
      if (!body.description.trim()) {
        setErrorMsg("Description is required.");
        return;
      }
      await createPayment(body);
      setNewPayment({
        amount: "",
        currency: "USD",
        payment_method: "Credit Card",
        description: "",
        course_code: "",
      });
      setShowCreateForm(false);
      await refreshAll();
      window.alert("Payment created successfully.");
    } catch (e) {
      console.error(e);
      setErrorMsg("Failed to create payment.");
    }
  }

  async function handleStatusUpdate(id, nextStatus) {
    setRowBusyId(id);
    setErrorMsg("");
    try {
      await updatePaymentStatus(id, nextStatus);
      await refreshAll();
    } catch (e) {
      console.error(e);
      setErrorMsg("Failed to update payment status.");
    } finally {
      setRowBusyId(null);
    }
  }

  async function handleDelete(id) {
    if (!window.confirm("Delete this payment? This cannot be undone.")) return;
    setRowBusyId(id);
    setErrorMsg("");
    try {
      await deletePayment(id);
      await refreshAll();
    } catch (e) {
      console.error(e);
      setErrorMsg("Failed to delete payment.");
    } finally {
      setRowBusyId(null);
    }
  }

  const getStatusColor = (status) => {
    switch (status) {
      case "Completed":
        return "#4CAF50";
      case "Pending":
        return "#FF9800";
      case "Failed":
        return "#F44336";
      case "Refunded":
        return "#9C27B0";
      default:
        return "#757575";
    }
  };

  const getMethodColor = (method) => {
    switch (method) {
      case "Credit Card":
        return "#2196F3";
      case "PayPal":
        return "#FFC107";
      case "Bank Transfer":
        return "#4CAF50";
      case "Debit Card":
        return "#795548";
      default:
        return "#757575";
    }
  };

  const formatCurrency = (amount, currency) => {
    try {
      return new Intl.NumberFormat("en-US", {
        style: "currency",
        currency,
      }).format(amount);
    } catch {
      return `${amount} ${currency}`;
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return "N/A";
    try {
      return new Date(dateString).toLocaleString();
    } catch {
      return dateString;
    }
  };

  return (
    <div style={{ padding: "20px", maxWidth: "1400px", margin: "0 auto" }}>
      {/* Header */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
        <h2 style={{ margin: 0 }}>Payment Management</h2>
        <div style={{ display: "flex", gap: 8 }}>
          <button onClick={() => setShowCreateForm((v) => !v)} style={btnPrimary}>
            {showCreateForm ? "Cancel" : "Create Payment"}
          </button>
          <button onClick={refreshAll} style={btnGhost}>
            Refresh
          </button>
        </div>
      </div>

      {/* Error message */}
      {errorMsg && (
        <div className="card" style={{ padding: 12, color: "#b71c1c", marginBottom: 12 }}>
          {errorMsg}
        </div>
      )}

      {/* Create form */}
      {showCreateForm && (
        <div style={formCard}>
          <h3>Create New Payment</h3>
          <form onSubmit={handleCreatePayment}>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 15, marginBottom: 15 }}>
              <div>
                <label>Amount</label>
                <input
                  type="number"
                  step="0.01"
                  value={newPayment.amount}
                  onChange={(e) => setNewPayment({ ...newPayment, amount: e.target.value })}
                  required
                  style={inputStyle}
                />
              </div>
              <div>
                <label>Currency</label>
                <select
                  value={newPayment.currency}
                  onChange={(e) => setNewPayment({ ...newPayment, currency: e.target.value })}
                  style={inputStyle}
                >
                  <option value="USD">USD</option>
                  <option value="EUR">EUR</option>
                  <option value="GBP">GBP</option>
                  <option value="AUD">AUD</option>
                </select>
              </div>
              <div>
                <label>Payment Method</label>
                <select
                  value={newPayment.payment_method}
                  onChange={(e) => setNewPayment({ ...newPayment, payment_method: e.target.value })}
                  style={inputStyle}
                >
                  <option value="Credit Card">Credit Card</option>
                  <option value="PayPal">PayPal</option>
                  <option value="Bank Transfer">Bank Transfer</option>
                  <option value="Debit Card">Debit Card</option>
                </select>
              </div>
              <div>
                <label>Course Code (Optional)</label>
                <input
                  type="text"
                  value={newPayment.course_code}
                  onChange={(e) => setNewPayment({ ...newPayment, course_code: e.target.value })}
                  style={inputStyle}
                  placeholder="e.g., COMP9900"
                />
              </div>
            </div>

            <div style={{ marginBottom: 15 }}>
              <label>Description</label>
              <input
                type="text"
                value={newPayment.description}
                onChange={(e) => setNewPayment({ ...newPayment, description: e.target.value })}
                required
                style={{ ...inputStyle, width: "100%" }}
                placeholder="Payment description..."
              />
            </div>

            <button type="submit" style={btnPrimary}>Create</button>
          </form>
        </div>
      )}

      {/* Summary cards */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 15, marginBottom: 30 }}>
        <div style={statCard}>
          <h3 style={{ margin: 0, fontSize: "2em" }}>{summary.total_payments || 0}</h3>
          <p style={{ margin: "5px 0 0 0", color: "#666" }}>Total Payments</p>
        </div>
        <div style={statCard}>
          <h3 style={{ margin: 0, fontSize: "2em" }}>{summary.completed_payments || 0}</h3>
          <p style={{ margin: "5px 0 0 0", color: "#666" }}>Completed</p>
        </div>
        <div style={statCard}>
          <h3 style={{ margin: 0, fontSize: "2em" }}>{summary.pending_payments || 0}</h3>
          <p style={{ margin: "5px 0 0 0", color: "#666" }}>Pending</p>
        </div>
        <div style={statCard}>
          <h3 style={{ margin: 0, fontSize: "2em" }}>{summary.failed_payments || 0}</h3>
          <p style={{ margin: "5px 0 0 0", color: "#666" }}>Failed</p>
        </div>
        <div style={statCard}>
          <h3 style={{ margin: 0, fontSize: "2em" }}>{summary.refunded_payments || 0}</h3>
          <p style={{ margin: "5px 0 0 0", color: "#666" }}>Refunded</p>
        </div>
        <div style={statCard}>
          <h3 style={{ margin: 0, fontSize: "2em" }}>
            {summary.total_amount_paid ? formatCurrency(summary.total_amount_paid, "USD") : "$0"}
          </h3>
          <p style={{ margin: "5px 0 0 0", color: "#666" }}>Total Paid</p>
        </div>
        <div style={statCard}>
          <h3 style={{ margin: 0, fontSize: "2em" }}>
            {summary.pending_amount ? formatCurrency(summary.pending_amount, "USD") : "$0"}
          </h3>
          <p style={{ margin: "5px 0 0 0", color: "#666" }}>Pending Amount</p>
        </div>
        <div style={statCard}>
          <h3 style={{ margin: 0, fontSize: "2em" }}>
            {summary.success_rate ? `${summary.success_rate.toFixed(1)}%` : "0%"}
          </h3>
          <p style={{ margin: "5px 0 0 0", color: "#666" }}>Success Rate</p>
        </div>
      </div>

      {/* Filters */}
      <div style={{ marginBottom: 20, display: "flex", gap: 20, flexWrap: "wrap" }}>
        <div style={{ display: "flex", gap: 10 }}>
          <label style={{ fontWeight: "bold", alignSelf: "center" }}>Status:</label>
          {["All", "Pending", "Completed", "Failed", "Refunded"].map((s) => (
            <button
              key={s}
              onClick={() => setStatusFilter(s)}
              style={{
                padding: "8px 16px",
                border: "none",
                borderRadius: 6,
                background: statusFilter === s ? "#333" : "#f0f0f0",
                color: statusFilter === s ? "white" : "#333",
                cursor: "pointer",
                fontWeight: statusFilter === s ? "bold" : "normal",
                transition: "all 0.2s",
              }}
            >
              {s}
            </button>
          ))}
        </div>

        <div style={{ display: "flex", gap: 10 }}>
          <label style={{ fontWeight: "bold", alignSelf: "center" }}>Method:</label>
          {["All", "Credit Card", "PayPal", "Bank Transfer", "Debit Card"].map((m) => (
            <button
              key={m}
              onClick={() => setMethodFilter(m)}
              style={{
                padding: "8px 16px",
                border: "none",
                borderRadius: 6,
                background: methodFilter === m ? "#333" : "#f0f0f0",
                color: methodFilter === m ? "white" : "#333",
                cursor: "pointer",
                fontWeight: methodFilter === m ? "bold" : "normal",
                transition: "all 0.2s",
              }}
            >
              {m}
            </button>
          ))}
        </div>
      </div>

      {/* Table */}
      {loading ? (
        <p>Loading…</p>
      ) : (
        <div style={{ overflowX: "auto" }}>
          <table style={tableStyle}>
            <thead>
              <tr>
                <th style={thStyle}>ID</th>
                <th style={thStyle}>Amount</th>
                <th style={thStyle}>Status</th>
                <th style={thStyle}>Method</th>
                <th style={thStyle}>Description</th>
                <th style={thStyle}>Course</th>
                <th style={thStyle}>Created</th>
                <th style={thStyle}>Due Date</th>
                <th style={thStyle}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {payments.map((p) => (
                <tr key={p.id} style={trStyle}>
                  <td style={tdStyle}><strong>#{p.id}</strong></td>
                  <td style={tdStyle}><strong>{formatCurrency(p.amount, p.currency)}</strong></td>
                  <td style={tdStyle}>
                    <span style={pill(getStatusColor(p.status))}>{p.status}</span>
                  </td>
                  <td style={tdStyle}>
                    <span style={pill(getMethodColor(p.payment_method))}>{p.payment_method}</span>
                  </td>
                  <td style={tdStyle}>{p.description}</td>
                  <td style={tdStyle}>{p.course_code ? <strong style={{ color: "#2196F3" }}>{p.course_code}</strong> : <span style={{ color: "#999" }}>N/A</span>}</td>
                  <td style={tdStyle}>{formatDate(p.created_at)}</td>
                  <td style={tdStyle}>{p.due_date ? formatDate(p.due_date) : "N/A"}</td>
                  <td style={tdStyle}>
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                      {p.status === "Pending" && (
                        <>
                          <button
                            onClick={() => handleStatusUpdate(p.id, "Completed")}
                            style={actionBtn("#4CAF50")}
                            disabled={rowBusyId === p.id}
                          >
                            {rowBusyId === p.id ? "Updating…" : "Complete"}
                          </button>
                          <button
                            onClick={() => handleStatusUpdate(p.id, "Failed")}
                            style={actionBtn("#F44336")}
                            disabled={rowBusyId === p.id}
                          >
                            {rowBusyId === p.id ? "Updating…" : "Fail"}
                          </button>
                        </>
                      )}
                      {p.status === "Completed" && (
                        <button
                          onClick={() => handleStatusUpdate(p.id, "Refunded")}
                          style={actionBtn("#9C27B0")}
                          disabled={rowBusyId === p.id}
                        >
                          {rowBusyId === p.id ? "Updating…" : "Refund"}
                        </button>
                      )}
                      <button
                        onClick={() => handleDelete(p.id)}
                        style={actionBtn("#607D8B")}
                        disabled={rowBusyId === p.id}
                      >
                        {rowBusyId === p.id ? "Deleting…" : "Delete"}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {payments.length === 0 && (
                <tr>
                  <td style={tdStyle} colSpan={9}>
                    <span className="muted">No payments found for current filters.</span>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

/* Styles */
const btnPrimary = {
  background: "#4CAF50",
  color: "white",
  border: "none",
  padding: "10px 16px",
  borderRadius: 6,
  cursor: "pointer",
  fontWeight: "bold",
};

const btnGhost = {
  background: "#f0f0f0",
  color: "#333",
  border: "none",
  padding: "10px 16px",
  borderRadius: 6,
  cursor: "pointer",
  fontWeight: "bold",
};

const formCard = {
  background: "white",
  padding: 20,
  borderRadius: 10,
  boxShadow: "0 2px 8px rgba(0,0,0,0.1)",
  marginBottom: 30,
};

const statCard = {
  background: "white",
  padding: 20,
  borderRadius: 10,
  boxShadow: "0 2px 8px rgba(0,0,0,0.1)",
  textAlign: "center",
};

const inputStyle = {
  width: "100%",
  padding: "8px 12px",
  border: "1px solid #ddd",
  borderRadius: 4,
  fontSize: 14,
  marginTop: 5,
};

const tableStyle = {
  width: "100%",
  borderCollapse: "collapse",
  background: "white",
  borderRadius: 8,
  overflow: "hidden",
  boxShadow: "0 2px 8px rgba(0,0,0,0.1)",
};

const thStyle = {
  background: "#333",
  color: "white",
  padding: 15,
  textAlign: "left",
  fontWeight: "bold",
};

const tdStyle = {
  padding: "12px 15px",
  borderBottom: "1px solid #eee",
  verticalAlign: "top",
};

const trStyle = { transition: "background 0.2s" };

const actionBtn = (bg) => ({
  padding: "6px 10px",
  border: "none",
  borderRadius: 4,
  background: bg,
  color: "white",
  cursor: "pointer",
  fontSize: "0.85em",
  fontWeight: "bold",
});

const pill = (bg) => ({
  display: "inline-block",
  padding: "4px 10px",
  borderRadius: 999,
  background: bg,
  color: "white",
  fontSize: "0.85em",
  fontWeight: "bold",
});
