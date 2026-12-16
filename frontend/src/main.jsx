import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  ArrowLeft,
  ArrowRight,
  Check,
  CircleHelp,
  Copy,
  X,
} from "lucide-react";
import { MarketGlobe } from "./market-globe.jsx";
import "./styles.css";

const API = import.meta.env.VITE_API_BASE || "/api/v1";
const cities = {
  bangalore: [12.97, 77.59],
  bengaluru: [12.97, 77.59],
  mumbai: [19.08, 72.88],
  delhi: [28.61, 77.21],
  jaipur: [26.91, 75.79],
  hyderabad: [17.39, 78.49],
  pune: [18.52, 73.86],
  chennai: [13.08, 80.27],
  kolkata: [22.57, 88.36],
  noida: [28.54, 77.39],
  gurgaon: [28.46, 77.03],
  gurugram: [28.46, 77.03],
  ahmedabad: [23.02, 72.57],
  kochi: [9.93, 76.27],
  lucknow: [26.85, 80.95],
  london: [51.51, -0.13],
  berlin: [52.52, 13.4],
  singapore: [1.35, 103.82],
  tokyo: [35.68, 139.69],
  sydney: [-33.87, 151.21],
  austin: [30.27, -97.74],
  texas: [31, -100],
  boise: [43.62, -116.2],
  toronto: [43.65, -79.38],
  india: [20.59, 78.96],
  global: [20, 0],
};
const pinFor = (location = "") => {
  const key = Object.keys(cities).find((name) =>
    location.toLowerCase().includes(name),
  );
  return key ? { lat: cities[key][0], lng: cities[key][1] } : null;
};
const formatLocation = (location = "") => location.replace(/\s*,\s*/g, ", ");
const api = async (path, options = {}) => {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 120000);
  try {
    const response = await fetch(API + path, {
      headers: { "Content-Type": "application/json" },
      ...options,
      signal: controller.signal,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = data.detail;
      const message =
        typeof detail === "string"
          ? detail
          : detail?.message ||
            detail?.error ||
            "The research run could not be completed.";
      throw Error(message);
    }
    if (path.startsWith("/reports/") && data.request_summary?.location) {
      data.request_summary.location = formatLocation(
        data.request_summary.location,
      );
    }
    return data;
  } catch (error) {
    if (error.name === "AbortError")
      throw Error(
        "The research request timed out. Check that the backend is running and try again.",
      );
    throw error;
  } finally {
    clearTimeout(timeout);
  }
};
const money = (value, currency) =>
  value == null
    ? "Not available"
    : currency === "INR"
      ? `₹${(value / 100000).toFixed(1)} LPA`
      : `${currency} ${Math.round(value).toLocaleString()}`;

function GlobeStage({ phase, location }) {
  const mode =
    phase === "working"
      ? "searching"
      : phase === "results"
        ? "focused"
        : "idle";
  const displayLocation = formatLocation(location);
  const [pin, setPin] = useState(() => pinFor(location));
  useEffect(() => {
    let active = true;
    const known = pinFor(location);
    if (phase === "landing" || known) {
      setPin(phase === "landing" ? null : known);
      return () => {
        active = false;
      };
    }
    const place = location.split(",")[0].trim();
    if (!place)
      return () => {
        active = false;
      };
    fetch(
      `https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(place)}&count=1&language=en&format=json`,
    )
      .then((response) => response.json())
      .then((data) => {
        const result = data.results?.[0];
        if (active && result)
          setPin({ lat: result.latitude, lng: result.longitude });
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [location, phase]);
  return (
    <div className={`reference-globe phase-${phase}`}>
      <MarketGlobe
        pin={pin}
        mode={mode}
        label={phase === "results" ? displayLocation : undefined}
        size={phase === "working" ? 760 : 1000}
      />
      <div className="globe-caption">
        {phase === "working" ? (
          <>
            LOCATING MARKET<b>{displayLocation || "Global"}</b>
          </>
        ) : phase === "results" ? (
          <>
            MARKET PINNED<b>{displayLocation}</b>
          </>
        ) : (
          <>
            GLOBAL TALENT MAP<b>Bengaluru · Austin · Singapore</b>
          </>
        )}
      </div>
    </div>
  );
}
function Header({ phase, reset }) {
  return (
    <header className="reference-header">
      <button className="reference-brand" onClick={reset}>
        <strong>
          market<span>scout</span>
        </strong>
      </button>
      <nav>
        <button className="header-cta" onClick={reset}>
          Start scouting <ArrowRight size={16} />
        </button>
      </nav>
    </header>
  );
}
function SplitHeadline({ children }) {
  return (
    <>
      {children.split(" ").map((word, wordIndex) => (
        <span className="headline-word" key={wordIndex}>
          {[...word].map((letter, index) => (
            <span
              key={index}
              style={{ "--delay": `${(wordIndex * 5 + index) * 24}ms` }}
            >
              {letter}
            </span>
          ))}
          &nbsp;
        </span>
      ))}
    </>
  );
}
function SearchForm({ value, setValue, start, busy }) {
  return (
    <form
      className="reference-search"
      onSubmit={(event) => {
        event.preventDefault();
        if (!busy) start(value);
      }}
    >
      <label>
        <small>Role</small>
        <input
          required
          value={value.role}
          onChange={(e) => setValue({ ...value, role: e.target.value })}
          placeholder="e.g. Data Analyst"
        />
      </label>
      <label>
        <small>Location</small>
        <input
          required
          value={value.location}
          onChange={(e) => setValue({ ...value, location: e.target.value })}
          placeholder="City, region, or country"
        />
      </label>
      <button disabled={busy}>
        {busy ? "Working…" : "Explore market"} <ArrowRight size={16} />
      </button>
    </form>
  );
}
function Landing({ start, busy }) {
  const [value, setValue] = useState({
    role: "",
    location: "",
    details: "",
    currency: "INR",
    target_postings: 40,
    approve_plan: true,
  });
  return (
    <section className="reference-panel landing-panel">
      <div className="reference-hero">
        <h1>
          <SplitHeadline>Know the talent</SplitHeadline>
          <br />
          <SplitHeadline>market before you hire.</SplitHeadline>
        </h1>
        <p>
          Demand, pay and skills from live job postings, with the evidence
          behind every number.
        </p>
        <SearchForm
          value={value}
          setValue={setValue}
          start={start}
          busy={busy}
        />
      </div>
    </section>
  );
}
const workflow = [
  "Intake",
  "Clarify",
  "Plan",
  "Fetch",
  "Enough?",
  "Analyse",
  "Brief",
];
function Workflow({ active, skipped = false }) {
  return (
    <div className="workflow">
      {workflow.map((name, index) => (
        <React.Fragment key={name}>
          <div
            className={`workflow-node ${index < active ? "done" : ""} ${index === active ? "active" : ""} ${skipped && name === "Clarify" ? "skip" : ""}`}
          >
            <span>{index < active ? <Check size={13} /> : index + 1}</span>
            <small>{name}</small>
          </div>
          {index < workflow.length - 1 && <hr />}
        </React.Fragment>
      ))}
    </div>
  );
}
function Working({ data }) {
  const [stage, setStage] = useState(0);
  const messages = [
    "Reading your request",
    "Preparing title variants and search scope",
    "Fetching postings from the jobs API",
    "Enough relevant postings?",
    "Analysing batches in parallel",
    "Writing the brief as structured output",
  ];
  useEffect(() => {
    const id = setInterval(
      () => setStage((value) => Math.min(value + 1, 5)),
      1600,
    );
    return () => clearInterval(id);
  }, []);
  return (
    <section className="reference-panel working-panel">
      <Workflow
        active={Math.min(5, stage + 1)}
        skipped={data?.status === "completed"}
      />
      <div className="working-status">
        <span className="status-spinner" />
        {data?.progress?.message || messages[stage]}
      </div>
      <div className="working-log">
        The scout is checking live postings, salary disclosure, employers and
        skill patterns.
      </div>
    </section>
  );
}
function DialogShell({ children }) {
  return <div className="reference-dialog-backdrop">{children}</div>;
}
function Clarify({ data, resume, busy }) {
  const [answers, setAnswers] = useState({});
  const existing = data.pending_questions.filter(
    (question) =>
      !data.request?.location ||
      !/city|region|country/i.test(question.question),
  );
  const questions = existing.length
    ? existing
    : [
        { id: "seniority", question: "What seniority level should we target?" },
        {
          id: "work_mode",
          question: "What working arrangement should we target?",
        },
      ];
  const update = (id, value) => setAnswers({ ...answers, [id]: value });
  return (
    <DialogShell>
      <form
        className="reference-card"
        onSubmit={(e) => {
          e.preventDefault();
          if (!busy) resume({ answers });
        }}
        role="dialog"
        aria-modal="true"
      >
        <span className="reference-badge">Paused · waiting for you</span>
        <h2>Let's narrow the search.</h2>
        <p>
          Choose the seniority and working arrangement so the search matches
          your hiring need.
        </p>
        {questions.map((question) => (
          <label className="dialog-field" key={question.id}>
            <span>{question.question}</span>
            {question.id === "seniority" ? (
              <select
                value={answers[question.id] || ""}
                onChange={(e) => update(question.id, e.target.value)}
                required
              >
                <option value="">Select level</option>
                <option>Junior</option>
                <option>Mid-level</option>
                <option>Senior</option>
                <option>Lead</option>
              </select>
            ) : question.id === "work_mode" ? (
              <select
                value={answers[question.id] || ""}
                onChange={(e) => update(question.id, e.target.value)}
                required
              >
                <option value="">Select work mode</option>
                <option>Remote</option>
                <option>Hybrid</option>
                <option>On-site</option>
              </select>
            ) : (
              <input
                value={answers[question.id] || ""}
                onChange={(e) => update(question.id, e.target.value)}
                placeholder="Your answer"
              />
            )}
          </label>
        ))}
        <button className="reference-button" disabled={busy}>
          {busy ? "Continuing…" : "Resume search"} <ArrowRight size={16} />
        </button>
      </form>
    </DialogShell>
  );
}
function Plan({ data, resume, busy }) {
  const [plan, setPlan] = useState(data.pending_plan);
  return (
    <DialogShell>
      <form
        className="reference-card"
        onSubmit={(e) => {
          e.preventDefault();
          if (!busy) resume({ approved: true, plan });
        }}
        role="dialog"
        aria-modal="true"
      >
        <span className="reference-badge">Paused · approve the plan</span>
        <h2>Review the search plan</h2>
        <p>Edit anything, then approve. Nothing is fetched until you do.</p>
        <label className="dialog-field">
          Job title variants (comma separated)
          <input
            value={plan.title_variants.join(", ")}
            onChange={(e) =>
              setPlan({
                ...plan,
                title_variants: e.target.value
                  .split(",")
                  .map((x) => x.trim())
                  .filter(Boolean),
              })
            }
          />
        </label>
        <p className="plan-location">
          Location: <b>{plan.location}</b>
        </p>
        <div className="plan-two">
          <label className="dialog-field">
            Posted within
            <select
              value={plan.date_range}
              onChange={(e) => setPlan({ ...plan, date_range: e.target.value })}
            >
              <option>last 14 days</option>
              <option>last 30 days</option>
              <option>last 60 days</option>
            </select>
          </label>
          <label className="dialog-field">
            Target postings
            <input
              type="number"
              value={plan.target_postings}
              onChange={(e) =>
                setPlan({ ...plan, target_postings: Number(e.target.value) })
              }
            />
          </label>
        </div>
        <button className="reference-button" disabled={busy}>
          {busy ? "Fetching…" : "Approve and fetch"} <ArrowRight size={16} />
        </button>
      </form>
    </DialogShell>
  );
}
function Tabs({ tab, setTab, report }) {
  const [copied, setCopied] = useState(false);
  const content =
    tab === "json" ? JSON.stringify(report, null, 2) : report.summary;
  const copy = () => {
    navigator.clipboard?.writeText(content);
    setCopied(true);
    setTimeout(() => setCopied(false), 1200);
  };
  return (
    <>
      <div className="result-tools">
        <div className="reference-tabs">
          {[
            ["brief", "Brief"],
            ["json", "JSON"],
            ["markdown", "Markdown"],
          ].map(([id, label]) => (
            <button
              className={tab === id ? "on" : ""}
              key={id}
              onClick={() => setTab(id)}
            >
              {label}
            </button>
          ))}
        </div>
        {tab !== "brief" && (
          <button className="copy-button" onClick={copy}>
            <Copy size={14} />
            {copied ? "Copied" : "Copy"}
          </button>
        )}
      </div>
      {tab !== "brief" && <pre className="result-code">{content}</pre>}
    </>
  );
}
function Results({ report, reset }) {
  const [tab, setTab] = useState("brief");
  const [currency, setCurrency] = useState(
    report.compensation.currency === "INR" ? "INR" : "USD",
  );
  const displayedCurrency =
    report.compensation.currency === "MIXED" ? "MIXED" : currency;
  return (
    <section className="reference-panel results-panel">
      <div className="results-wrap">
        <div className="results-top">
          <button className="plain-link" onClick={reset}>
            <ArrowLeft size={15} /> New search
          </button>
          <span className="result-tag">{report.request_summary.location}</span>
          <span className="result-tag">
            {report.research_id} · checkpointed
          </span>
        </div>
        <div className="reference-eyebrow results-eyebrow">MARKET BRIEF</div>
        <h2 className="results-title">
          {report.request_summary.role}{" "}
          <span>in {report.request_summary.location}</span>
        </h2>
        <Tabs tab={tab} setTab={setTab} report={report} />
        {tab === "brief" && (
          <>
            <div className="currency-row">
              <div className="currency-switch">
                <button
                  className={displayedCurrency === "INR" ? "on" : ""}
                  onClick={() => setCurrency("INR")}
                >
                  ₹ LPA
                </button>
                <button
                  className={displayedCurrency === "USD" ? "on" : ""}
                  onClick={() => setCurrency("USD")}
                >
                  $ / yr
                </button>
              </div>
            </div>
            <div className="stat-grid">
              <div className="result-card">
                <small>OPEN ROLES</small>
                <b>{report.demand.relevant_postings.toLocaleString()}</b>
                <span>{report.demand.recent_postings} posted recently</span>
              </div>
              <div className="result-card">
                <small>MEDIAN COMPENSATION</small>
                <b>{money(report.compensation.median, displayedCurrency)}</b>
                <span>
                  {money(report.compensation.middle_50_min, displayedCurrency)}{" "}
                  to{" "}
                  {money(report.compensation.middle_50_max, displayedCurrency)}
                </span>
              </div>
              <div className="result-card">
                <small>HIRING OUTLOOK</small>
                <b className="outlook-value">{report.hiring_outlook.label}</b>
                <span>{report.hiring_outlook.reason}</span>
              </div>
              <div className="result-card">
                <small>TOP SKILLS IN DEMAND</small>
                <div className="skill-cloud">
                  {report.skills.slice(0, 5).map((skill) => (
                    <span key={skill.skill}>{skill.skill}</span>
                  ))}
                </div>
                <span>Across {report.demand.relevant_postings} postings</span>
              </div>
            </div>
            <div className="result-divider" />
            <div className="result-columns">
              <section className="result-card wide">
                <small>SUMMARY</small>
                <p>{report.summary}</p>
                <h3>Signals and evidence</h3>
                <ul className="insight-list">
                  {report.insights.map((insight) => (
                    <li key={insight.statement}>
                      <strong className={insight.confidence}>
                        {insight.confidence}
                      </strong>
                      <span>
                        {insight.statement}
                        <em>{insight.postings_behind_it} postings</em>
                      </span>
                    </li>
                  ))}
                </ul>
              </section>
              <section className="result-card wide">
                <small>RECOMMENDATIONS</small>
                <p className="label-muted">Suggested title</p>
                <b>{report.recommendations.suggested_title}</b>
                <p className="label-muted">Indicative salary band</p>
                <b>{report.recommendations.salary_band}</b>
                <p className="label-muted">Lead the job description with</p>
                <div className="skill-cloud">
                  {report.recommendations.skills_to_lead_with.map((skill) => (
                    <span key={skill}>{skill}</span>
                  ))}
                </div>
              </section>
            </div>
            <section className="skills-result">
              <h3>Skills in demand</h3>
              {report.skills.slice(0, 8).map((skill) => (
                <div className="skill-line" key={skill.skill}>
                  <span>{skill.skill}</span>
                  <i>
                    <b style={{ width: `${skill.share_of_postings * 100}%` }} />
                  </i>
                  <small>{Math.round(skill.share_of_postings * 100)}%</small>
                </div>
              ))}
            </section>
            <section className="jobs-result">
              <h3>Open positions</h3>
              {report.postings.slice(0, 8).map((posting) => (
                <a
                  className="job-row"
                  href={posting.url}
                  target="_blank"
                  rel="noreferrer"
                  key={posting.id}
                >
                  <span className="job-logo">
                    {posting.company?.[0] || "J"}
                  </span>
                  <span>
                    <b>{posting.title}</b>
                    <small>
                      {posting.company} · {posting.location}
                    </small>
                  </span>
                  <strong>
                    {posting.salary_min
                      ? money(
                          posting.salary_min,
                          posting.salary_currency || displayedCurrency,
                        )
                      : "Pay not listed"}
                  </strong>
                </a>
              ))}
            </section>
          </>
        )}
      </div>
    </section>
  );
}
function App() {
  const [phase, setPhase] = useState("landing");
  const [data, setData] = useState(null);
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const start = async (payload) => {
    setError("");
    setBusy(true);
    const request = { ...payload, approve_plan: true, target_postings: 40 };
    setData({ request });
    setPhase("working");
    try {
      const result = await api("/research", {
        method: "POST",
        body: JSON.stringify(request),
      });
      setData({ ...result, request });
      setPhase(
        result.status === "needs_clarification"
          ? "clarify"
          : result.status === "needs_approval"
            ? "plan"
            : "working",
      );
      if (result.report_id) {
        setReport(await api(`/reports/${result.report_id}`));
        setPhase("results");
      }
    } catch (e) {
      setError(e.message);
      setPhase("landing");
    } finally {
      setBusy(false);
    }
  };
  const resume = async (payload) => {
    setError("");
    setBusy(true);
    setData({
      ...data,
      progress: {
        stage: "research_with_tools",
        message: "Fetching live job postings and analysing the market.",
      },
    });
    setPhase("working");
    try {
      const result = await api(`/research/${data.research_id}/resume`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setData({ ...result, request: data.request });
      setPhase(result.status === "needs_approval" ? "plan" : "working");
      if (result.report_id) {
        setReport(await api(`/reports/${result.report_id}`));
        setPhase("results");
      }
    } catch (e) {
      setError(e.message);
      setPhase(payload.answers ? "clarify" : "plan");
    } finally {
      setBusy(false);
    }
  };
  const reset = () => {
    setBusy(false);
    setData(null);
    setReport(null);
    setError("");
    setPhase("landing");
  };
  return (
    <div className="reference-app" data-phase={phase}>
      <Header phase={phase} reset={reset} />
      <GlobeStage
        phase={phase}
        location={
          report?.request_summary.location || data?.request?.location || ""
        }
      />
      {phase === "landing" && (
        <Landing start={(payload) => start(payload)} busy={busy} />
      )}{" "}
      {phase === "working" && <Working data={data} />}{" "}
      {phase === "clarify" && <Working data={data} />}{" "}
      {phase === "plan" && <Working data={data} />}{" "}
      {phase === "clarify" && (
        <Clarify data={data} resume={resume} busy={busy} />
      )}{" "}
      {phase === "plan" && <Plan data={data} resume={resume} busy={busy} />}{" "}
      {phase === "results" && report && (
        <Results report={report} reset={reset} />
      )}{" "}
      {error && (
        <div className="reference-error">
          <CircleHelp size={16} />
          {error}
          <button onClick={() => setError("")}>
            <X size={15} />
          </button>
        </div>
      )}
    </div>
  );
}
createRoot(document.getElementById("root")).render(<App />);
