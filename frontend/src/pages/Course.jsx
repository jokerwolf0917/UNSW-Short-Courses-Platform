import { useEffect, useState } from "react";
import { getCourses, getCoursesByStatus } from "../api/course";

export default function Course() {
  const [courses, setCourses] = useState([]);
  const [filter, setFilter] = useState("All");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadCourses();
  }, [filter]);

  const loadCourses = async () => {
    setLoading(true);
    try {
      let data;
      if (filter === "All") {
        data = await getCourses();
      } else {
        data = await getCoursesByStatus(filter);
      }
      setCourses(data);
    } catch (error) {
      console.error("Failed to load courses:", error);
    } finally {
      setLoading(false);
    }
  };

  // Calculate statistics
  const stats = {
    total: courses.length,
    completed: courses.filter(c => c.status === "Complete").length,
    inProgress: courses.filter(c => c.status === "In progress").length,
    enrolled: courses.filter(c => c.status === "Enrolled").length,
    totalCredits: courses.reduce((sum, c) => sum + c.units_of_credit, 0),
    avgMark: courses
      .filter(c => c.mark !== null && c.mark !== "N/A")
      .reduce((sum, c, _, arr) => {
        return arr.length > 0 ? sum + parseFloat(c.mark) / arr.length : 0;
      }, 0)
  };

  const getStatusColor = (status) => {
    switch (status) {
      case "Complete": return "#4CAF50";
      case "In progress": return "#FF9800";
      case "Enrolled": return "#2196F3";
      default: return "#757575";
    }
  };

  const getMarkColor = (mark) => {
    if (!mark || mark === "N/A") return "#757575";
    const m = parseFloat(mark);
    if (m >= 85) return "#4CAF50";
    if (m >= 75) return "#8BC34A";
    if (m >= 65) return "#FF9800";
    return "#F44336";
  };

  return (
    <div style={{ padding: "20px", maxWidth: "1400px", margin: "0 auto" }}>
      <h2 style={{ marginBottom: "20px" }}>Course Management</h2>

      {/* Statistics Cards */}
      <div style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
        gap: "15px",
        marginBottom: "30px"
      }}>
        <div style={statCard}>
          <h3 style={{ margin: 0, fontSize: "2em", color: "#2196F3" }}>{stats.total}</h3>
          <p style={{ margin: "5px 0 0 0", color: "#666" }}>Total Courses</p>
        </div>
        <div style={statCard}>
          <h3 style={{ margin: 0, fontSize: "2em", color: "#4CAF50" }}>{stats.completed}</h3>
          <p style={{ margin: "5px 0 0 0", color: "#666" }}>Completed</p>
        </div>
        <div style={statCard}>
          <h3 style={{ margin: 0, fontSize: "2em", color: "#FF9800" }}>{stats.inProgress}</h3>
          <p style={{ margin: "5px 0 0 0", color: "#666" }}>In Progress</p>
        </div>
        <div style={statCard}>
          <h3 style={{ margin: 0, fontSize: "2em", color: "#9C27B0" }}>{stats.totalCredits}</h3>
          <p style={{ margin: "5px 0 0 0", color: "#666" }}>Total Credits</p>
        </div>
        <div style={statCard}>
          <h3 style={{ margin: 0, fontSize: "2em", color: "#00BCD4" }}>{stats.avgMark.toFixed(1)}</h3>
          <p style={{ margin: "5px 0 0 0", color: "#666" }}>Average Mark</p>
        </div>
      </div>

      {/* Filter Buttons */}
      <div style={{ marginBottom: "20px", display: "flex", gap: "10px" }}>
        {["All", "Complete", "In progress", "Enrolled"].map(status => (
          <button
            key={status}
            onClick={() => setFilter(status)}
            style={{
              padding: "8px 16px",
              border: "none",
              borderRadius: "6px",
              background: filter === status ? "#333" : "#f0f0f0",
              color: filter === status ? "white" : "#333",
              cursor: "pointer",
              fontWeight: filter === status ? "bold" : "normal",
              transition: "all 0.3s"
            }}
          >
            {status}
          </button>
        ))}
      </div>

      {/* Course List */}
      {loading ? (
        <p>Loading...</p>
      ) : (
        <div style={{ overflowX: "auto" }}>
          <table style={tableStyle}>
            <thead>
              <tr>
                <th style={thStyle}>Course Code</th>
                <th style={thStyle}>Course Name</th>
                <th style={thStyle}>Mark</th>
                <th style={thStyle}>Status</th>
                <th style={thStyle}>Credits</th>
                <th style={thStyle}>Term</th>
              </tr>
            </thead>
            <tbody>
              {courses.map((course, index) => (
                <tr key={index} style={trStyle}>
                  <td style={tdStyle}>
                    <strong>{course.course_code}</strong>
                  </td>
                  <td style={tdStyle}>{course.course_name}</td>
                  <td style={tdStyle}>
                    <span style={{
                      padding: "4px 12px",
                      borderRadius: "4px",
                      background: course.mark ? getMarkColor(course.mark) : "#f5f5f5",
                      color: course.mark ? "white" : "#999",
                      fontWeight: "bold"
                    }}>
                      {course.mark || "N/A"}
                    </span>
                  </td>
                  <td style={tdStyle}>
                    <span style={{
                      padding: "4px 12px",
                      borderRadius: "4px",
                      background: getStatusColor(course.status),
                      color: "white",
                      fontSize: "0.9em"
                    }}>
                      {course.status}
                    </span>
                  </td>
                  <td style={tdStyle}>{course.units_of_credit}</td>
                  <td style={tdStyle}>{course.term_registered}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

const statCard = {
  background: "white",
  padding: "20px",
  borderRadius: "10px",
  boxShadow: "0 2px 8px rgba(0,0,0,0.1)",
  textAlign: "center"
};

const tableStyle = {
  width: "100%",
  borderCollapse: "collapse",
  background: "white",
  borderRadius: "8px",
  overflow: "hidden",
  boxShadow: "0 2px 8px rgba(0,0,0,0.1)"
};

const thStyle = {
  background: "#333",
  color: "white",
  padding: "15px",
  textAlign: "left",
  fontWeight: "bold"
};

const tdStyle = {
  padding: "12px 15px",
  borderBottom: "1px solid #eee"
};

const trStyle = {
  transition: "background 0.2s"
};
