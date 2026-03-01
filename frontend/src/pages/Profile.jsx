import { useContext, useEffect, useState } from "react";
import { AuthContext } from "../context/AuthProvider";
import { getUserInfo, updateProfile } from "../api/user";
import "../styles/layout.css";

export default function Profile() {
  const { user, refreshMe } = useContext(AuthContext);
  const [loading, setLoading] = useState(true);
  const [msg, setMsg] = useState("");

  const [displayName, setDisplayName] = useState("");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [dob, setDob] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [country, setCountry] = useState("");
  const [city, setCity] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const me = await getUserInfo();
        setDisplayName(me.display_name || me.username || "");
        setFirstName(me.first_name || "");
        setLastName(me.last_name || "");
        setDob((me.date_of_birth || "").slice(0, 10));
        setEmail(me.email || "");
        setPhone(me.phone || "");
        setCountry(me.country || "");
        setCity(me.city || "");
      } catch (e) {
        setMsg(e.message || "Failed to load profile.");
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const onSave = async (e) => {
    e.preventDefault();
    setMsg("");
    try {
      await updateProfile({
        display_name: displayName,
        first_name: firstName,
        last_name: lastName,
        date_of_birth: dob || null,
        email,
        phone,
        country,
        city,
      });
      await refreshMe();
      setMsg("Saved.");
    } catch (e) {
      setMsg(e.message || "Save failed.");
    }
  };

  if (loading) return <div className="card">Loading profile…</div>;

  return (
    <div className="grid" style={{ gap: 16 }}>
      <div className="section-title">
        <h2 style={{ margin: 0 }}>Profile</h2>
        <span className="badge">Account: {user?.username}</span>
      </div>

      <form onSubmit={onSave} className="grid" style={{ gap: 16 }}>
        <section className="card">
          <div className="section-title">
            <h3 style={{ margin: 0 }}>Basic Info</h3>
          </div>
          <div className="form-grid">
            <div>
              <label className="label">Display name</label>
              <input
                className="input"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
              />
            </div>
            <div>
              <label className="label">First name</label>
              <input
                className="input"
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
              />
            </div>
            <div>
              <label className="label">Last name</label>
              <input
                className="input"
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
              />
            </div>
            <div>
              <label className="label">Date of birth</label>
              <input
                className="input"
                type="date"
                value={dob}
                onChange={(e) => setDob(e.target.value)}
              />
            </div>
          </div>
        </section>

        <section className="card">
          <div className="section-title">
            <h3 style={{ margin: 0 }}>Contact</h3>
          </div>
          <div className="form-grid">
            <div>
              <label className="label">Email</label>
              <input
                className="input"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <div>
              <label className="label">Phone</label>
              <input
                className="input"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
              />
            </div>
            <div>
              <label className="label">Country</label>
              <input
                className="input"
                value={country}
                onChange={(e) => setCountry(e.target.value)}
              />
            </div>
            <div>
              <label className="label">City</label>
              <input
                className="input"
                value={city}
                onChange={(e) => setCity(e.target.value)}
              />
            </div>
          </div>
        </section>

        {msg && (
          <div
            className="card"
            style={{
              borderColor: "#203152",
              background: "#101625",
              color: "#bcd2f7",
              textAlign: "center",
            }}
          >
            {msg}
          </div>
        )}

        <div style={{ display: "flex", justifyContent: "center" }}>
          <button type="submit" className="btn btn-primary save-btn">
            Save
          </button>
        </div>
      </form>
    </div>
  );
}
