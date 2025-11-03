
import { useEffect, useMemo, useState } from "react";
import "./App.css";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";

const API = (import.meta.env.VITE_API_URL || "http://localhost:4000").replace(/\/$/, "");
const DEFAULT_GEO = import.meta.env.VITE_DEFAULT_GEO || "US";

export default function App() {
  const [geo, setGeo] = useState(DEFAULT_GEO);
  const [trends, setTrends] = useState([]);
  const [selected, setSelected] = useState(null);
  const [series, setSeries] = useState([]);
  const [news, setNews] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const loadTrends = async () => {
      setError("");
      setLoading(true);
      try {
        const res = await fetch(`${API}/api/trends/top?geo=${encodeURIComponent(geo)}`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        setTrends(data.trends || []);
        if (data.trends?.length) {
          setSelected(data.trends[0].query);
        }
      } catch (e) {
        setError(e.message || "Failed to load trends");
      } finally {
        setLoading(false);
      }
    };
    loadTrends();
  }, [geo]);

  useEffect(() => {
    const loadSeriesAndNews = async () => {
      if (!selected) return;
      setError("");
      setLoading(true);
      try {
        const [sRes, nRes] = await Promise.all([
          fetch(`${API}/api/trends/interest-over-time?geo=${encodeURIComponent(geo)}&q=${encodeURIComponent(selected)}`),
          fetch(`${API}/api/news?q=${encodeURIComponent(selected)}&geo=${encodeURIComponent(geo)}`)
        ]);
        if (!sRes.ok) throw new Error(`Series HTTP ${sRes.status}`);
        if (!nRes.ok) throw new Error(`News HTTP ${nRes.status}`);
        const sData = await sRes.json();
        const nData = await nRes.json();
        setSeries(sData.series || []);
        setNews(nData.articles || []);
      } catch (e) {
        setError(e.message || "Failed to load details");
      } finally {
        setLoading(false);
      }
    };
    loadSeriesAndNews();
  }, [selected, geo]);

  return (
    <div className="container">
      <header className="header">
        <h1>Live Trends & News Dashboard</h1>
        <div className="controls">
          <label>
            Region (geo):
            <select value={geo} onChange={(e) => setGeo(e.target.value)}>
              <option value="US">United States</option>
              <option value="GB">United Kingdom</option>
              <option value="IL">Israel</option>
              <option value="DE">Germany</option>
              <option value="FR">France</option>
              <option value="JP">Japan</option>
              <option value="IN">India</option>
              <option value="BR">Brazil</option>
            </select>
          </label>
        </div>
      </header>

      <main className="grid">
        <section className="panel">
          <h2>Top Trending Searches</h2>
          {loading && <div className="loading">Loading…</div>}
          {error && <div className="error">{error}</div>}
          <ul className="trend-list">
            {trends.map((t) => (
              <li
                key={t.query}
                className={selected === t.query ? "active" : ""}
                onClick={() => setSelected(t.query)}
                title={t.title || t.query}
              >
                <span className="trend-title">{t.title || t.query}</span>
                {t.formattedTraffic && <span className="trend-traffic">{t.formattedTraffic}</span>}
              </li>
            ))}
          </ul>
        </section>

        <section className="panel">
          <h2>{selected ? `Interest over time: ${selected}` : "Pick a trend"}</h2>
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height={320}>
              <LineChart data={series}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="date" minTickGap={24} />
                <YAxis />
                <Tooltip />
                <Line type="monotone" dataKey="value" dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="panel panel-news">
          <h2>Latest News</h2>
          <div className="news-grid">
            {news.map((n) => (
              <a key={n.link} className="news-card" href={n.link} target="_blank" rel="noreferrer">
                <div className="news-source">{n.source}</div>
                <div className="news-title">{n.title}</div>
                <div className="news-time">{n.published}</div>
              </a>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
