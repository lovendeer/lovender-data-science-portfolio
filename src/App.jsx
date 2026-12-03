import { useEffect, useRef, useState } from "react";
import {
  ArrowUpRight,
  ArrowRight,
  ArrowLeft,
  LayoutDashboard,
  FlaskConical,
  UserRound,
  Mail,
  Github,
  Linkedin,
  Download,
  Database,
  ShoppingBag,
  Bike,
  UsersRound,
  Check,
  CircleArrowOutUpRight as CircleArrowUpRight,
  Menu,
  X,
  RefreshCw,
  ExternalLink,
  FileJson,
  BookOpen,
  ShieldCheck,
  Clock3,
} from "lucide-react";
import {
  PROJECTS,
  useProjectData,
  formatValue,
  displayLabel,
  downloadFile,
} from "./data.js";
import { ChartPanel, DataChart } from "./Charts.jsx";

const ICONS = { retail: ShoppingBag, mobility: Bike, churn: UsersRound };
const CV = `${import.meta.env.BASE_URL}cv/Lovender_Kweyu_CV.pdf`;

function SourceBadge({ source }) {
  return source ? (
    <a
      className="source-badge"
      href={source.url}
      target="_blank"
      rel="noreferrer"
    >
      <Database size={12} />
      {source.name}
      <ArrowUpRight size={12} />
      <span className="sr-only"> (opens in a new tab)</span>
    </a>
  ) : (
    <span className="source-badge">
      <Database size={12} />
      Public dataset · awaiting analysis
    </span>
  );
}

function Sidebar({ page, navigate, open, setOpen }) {
  return (
    <>
      <div className="mobile-top">
        <a
          href="#overview"
          className="wordmark"
          onClick={() => navigate("overview")}
        >
          lk<span>.</span>
        </a>
        <span>LOVENDER KWEYU</span>
        <button
          className="icon-button"
          aria-label={open ? "Close navigation" : "Open navigation"}
          aria-expanded={open}
          aria-controls="site-navigation"
          onClick={() => setOpen(!open)}
        >
          {open ? <X /> : <Menu />}
        </button>
      </div>
      <aside
        className={`sidebar ${open ? "is-open" : ""}`}
        id="site-navigation"
      >
        <a
          href="#overview"
          className="wordmark desktop-wordmark"
          aria-label="Lovender Kweyu — overview"
          onClick={() => navigate("overview")}
        >
          lk<span>.</span>
        </a>
        <div className="rail-identity">
          <strong>LOVENDER KWEYU</strong>
          <span>Data analyst & developer</span>
        </div>
        <div className="rail-divider" />
        <span className="rail-label">THE WORKSPACE</span>
        <nav aria-label="Main navigation">
          <a
            href="#overview"
            aria-current={page === "overview" ? "page" : undefined}
            onClick={() => navigate("overview")}
          >
            <LayoutDashboard size={18} />
            Overview
            <ArrowUpRight size={15} className="nav-arrow" />
          </a>
          <a
            href="#projects"
            aria-current={
              page === "projects" ||
              PROJECTS.some((project) => project.slug === page)
                ? "page"
                : undefined
            }
            onClick={() => navigate("projects")}
          >
            <FlaskConical size={18} />
            Project lab<span className="nav-count">03</span>
          </a>
          <a
            href="#about"
            aria-current={page === "about" ? "page" : undefined}
            onClick={() => navigate("about")}
          >
            <UserRound size={18} />
            About me
          </a>
        </nav>
        <div className="rail-note">
          <span className="status-dot" />
          <span>
            Curious by nature.
            <br />
            Analytical by practice.
          </span>
          <div className="tiny-spark" aria-hidden="true">
            ✳
          </div>
        </div>
        <div className="rail-bottom">
          <a className="rail-cv" href={CV} download>
            <Download size={16} />
            Download CV
            <ArrowUpRight size={14} />
          </a>
          <div className="rail-social">
            <a
              href="https://github.com/lovendeer"
              aria-label="GitHub profile"
              target="_blank"
              rel="noreferrer"
            >
              <Github size={18} />
            </a>
            <a
              href="https://linkedin.com/in/lovender-kweyu"
              aria-label="LinkedIn profile"
              target="_blank"
              rel="noreferrer"
            >
              <Linkedin size={18} />
            </a>
            <a
              href="mailto:lovenderkweyu@gmail.com"
              aria-label="Email Lovender"
            >
              <Mail size={18} />
            </a>
          </div>
          <p>Thoughtfully built. Open to possibility.</p>
        </div>
      </aside>
    </>
  );
}

function Portrait({ small = false }) {
  const [failed, setFailed] = useState(false);
  return (
    <div className={`portrait ${small ? "portrait-small" : ""}`}>
      {!failed ? (
        <img
          src={`${import.meta.env.BASE_URL}portrait.jpg`}
          alt="Lovender Hellen Kweyu"
          onError={() => setFailed(true)}
        />
      ) : (
        <span aria-label="Lovender Kweyu initials">
          LK<span className="initial-dot">.</span>
        </span>
      )}
    </div>
  );
}

function Hero({ navigate }) {
  return (
    <section className="hero">
      <div className="hero-copy">
        <div className="hero-kicker">
          <span className="small-line" /> THE INTERSECTION OF DATA & POSSIBILITY
        </div>
        <h1>
          Data, with
          <br />
          <em>perspective.</em>
          <span className="hero-period">*</span>
        </h1>
        <p className="hero-intro">
          Hi, I’m <strong>Lovender.</strong> I turn complex data into
          <br className="desktop-break" /> clear insights and thoughtful digital
          experiences.
        </p>
        <p className="hero-detail">
          An analytical mind. A builder’s instinct. A curiosity
          <br className="desktop-break" /> for what the numbers are really
          telling us.
        </p>
        <div className="hero-actions">
          <button
            className="button primary"
            onClick={() => {
              document.getElementById("selected-work")?.scrollIntoView({
                behavior: window.matchMedia("(prefers-reduced-motion: reduce)")
                  .matches
                  ? "instant"
                  : "smooth",
              });
            }}
          >
            Explore my work
            <ArrowUpRight size={17} />
          </button>
          <a
            className="hero-about"
            href="#about"
            onClick={() => navigate("about")}
          >
            A little about me
            <ArrowRight size={15} />
          </a>
        </div>
      </div>
      <div className="hero-art">
        <div className="art-topline">
          <span>ANALYSIS IS A WAY OF SEEING.</span>
          <span>↗</span>
        </div>
        <div className="orbital orbital-one" />
        <div className="orbital orbital-two" />
        <div className="orbital orbital-three" />
        <div className="portrait-wrap">
          <Portrait />
          <span className="portrait-caption">LOVENDER HELLEN KWEYU</span>
        </div>
        <span className="art-asterisk" aria-hidden="true">
          ✳
        </span>
        <div className="art-label">
          <span className="status-dot" />
          Data analyst.
          <br />
          <span className="art-indent">Developer. Always learning.</span>
        </div>
        <div className="art-coordinate" aria-hidden="true">
          [ CURIOSITY → CLARITY ]
        </div>
      </div>
    </section>
  );
}

function ProjectCard({ project, state, navigate }) {
  const Icon = ICONS[project.slug];
  const data = state?.data;
  const preview = data?.charts?.find(
    (chart) => chart.type !== "scatter" && chart.data?.length,
  );
  return (
    <article className={`project-card ${project.color}`}>
      <div className="project-card-top">
        <span className="project-symbol">
          <Icon size={21} strokeWidth={1.5} />
        </span>
        <span className="project-number">STUDY / {project.number}</span>
      </div>
      <span className="project-domain">{project.domain}</span>
      <h3>{project.title}</h3>
      <p>{project.description}</p>
      <div className="project-preview">
        {preview ? (
          <DataChart chart={preview} compact />
        ) : (
          <div className="preview-placeholder">
            <Database size={24} strokeWidth={1} />
            <span>
              {state?.status === "error"
                ? "Analysis temporarily unavailable"
                : "Loading reproducible analysis…"}
            </span>
          </div>
        )}
      </div>
      <SourceBadge source={data?.source} />
      <div className="project-tags">
        {project.tags.map((tag) => (
          <span key={tag}>{tag}</span>
        ))}
      </div>
      <button className="project-open" onClick={() => navigate(project.slug)}>
        <span>Explore the analysis</span>
        <CircleArrowUpRight size={26} strokeWidth={1.4} />
        <span className="sr-only">: {project.title}</span>
      </button>
    </article>
  );
}

function Projects({ states, navigate, standalone = false }) {
  return (
    <section
      id="selected-work"
      className={`selected-work ${standalone ? "standalone-projects" : ""}`}
    >
      <div className="section-heading">
        <div>
          <span className="eyebrow">
            {standalone ? "THE PROJECT LAB" : "CURIOSITY, PUT TO WORK"}
          </span>
          {standalone ? (
            <h1>
              Small questions.
              <br />
              <em>Deeper investigations.</em>
            </h1>
          ) : (
            <h2>
              Selected explorations<span className="heading-dot">.</span>
            </h2>
          )}
        </div>
        <span className="section-index">01 — 03 / PERSONAL PROJECTS</span>
      </div>
      <p className="section-description">
        Real public data. Reproducible methods. Insights you can explore for
        yourself.
      </p>
      <div className="project-grid">
        {PROJECTS.map((project) => (
          <ProjectCard
            key={project.slug}
            project={project}
            state={states[project.slug]}
            navigate={navigate}
          />
        ))}
      </div>
      <div className="honesty-note">
        <ShieldCheck size={15} />
        <p>
          Independent learning projects, built with public datasets. These are
          not KRA or freelance client outcomes.
        </p>
      </div>
    </section>
  );
}

function Approach() {
  return (
    <section className="approach">
      <div className="approach-intro">
        <span className="eyebrow">HOW I THINK</span>
        <h2>
          Good questions.
          <br />
          <em>Honest answers.</em>
        </h2>
        <p>
          The interesting part isn’t just the result.
          <br />
          It’s how you get there.
        </p>
      </div>
      <div className="approach-steps">
        {[
          [
            "01",
            "Start with the question",
            "Give the analysis a purpose before giving it a model.",
          ],
          [
            "02",
            "Respect the data",
            "Understand the source, inspect the quality, and document the choices.",
          ],
          [
            "03",
            "Make the insight useful",
            "Communicate what matters—and be clear about what we don’t know.",
          ],
        ].map(([number, title, body]) => (
          <div key={number}>
            <span>{number}</span>
            <div>
              <h3>{title}</h3>
              <p>{body}</p>
            </div>
            <ArrowUpRight size={16} />
          </div>
        ))}
      </div>
    </section>
  );
}

function Contact() {
  return (
    <section className="contact">
      <div>
        <span className="eyebrow">LET’S CONNECT THE DOTS</span>
        <h2>
          Have a question worth
          <br />
          <em>exploring?</em>
        </h2>
      </div>
      <a href="mailto:lovenderkweyu@gmail.com" className="contact-link">
        <span>
          Let’s talk
          <ArrowUpRight size={28} />
        </span>
        <small>lovenderkweyu@gmail.com</small>
      </a>
    </section>
  );
}

function ModelTable({ models = [] }) {
  if (!models.length)
    return (
      <p className="empty-note">
        No model evaluations were published for this study.
      </p>
    );
  const metrics = [
    ...new Set(models.flatMap((model) => Object.keys(model.metrics || {}))),
  ];
  return (
    <div
      className="table-scroll"
      tabIndex={0}
      role="region"
      aria-label="Fixed model evaluation results"
    >
      <table className="model-table">
        <caption>
          Published model comparison · unmodified by exploratory filters
        </caption>
        <thead>
          <tr>
            <th scope="col">Model</th>
            {metrics.map((metric) => (
              <th scope="col" key={metric}>
                {displayLabel(metric)}
              </th>
            ))}
            <th scope="col">Evaluation notes</th>
          </tr>
        </thead>
        <tbody>
          {models.map((model) => (
            <tr key={model.name}>
              <th scope="row">{model.name}</th>
              {metrics.map((metric) => (
                <td key={metric}>{formatValue(model.metrics?.[metric])}</td>
              ))}
              <td>{model.note || "See methodology for evaluation details."}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Evidence({ data }) {
  const [section, setSection] = useState("methodology");
  return (
    <section className="evidence">
      <div className="evidence-heading">
        <div>
          <span className="eyebrow">SHOWING THE WORK</span>
          <h2>Behind the analysis</h2>
        </div>
        <BookOpen size={24} strokeWidth={1.3} />
      </div>
      <div className="evidence-tabs" aria-label="Analysis documentation">
        {[
          ["methodology", "Methodology"],
          ["quality", "Data & source"],
          ["limitations", "Limitations"],
        ].map(([value, label]) => (
          <button
            key={value}
            aria-pressed={section === value}
            onClick={() => setSection(value)}
          >
            {label}
          </button>
        ))}
      </div>
      <div className="evidence-body">
        {section === "methodology" ? (
          <ol className="methodology-list">
            {(data.methodology || []).map((step, index) => (
              <li key={index}>
                <span>{String(index + 1).padStart(2, "0")}</span>
                <p>{step}</p>
              </li>
            ))}
          </ol>
        ) : section === "quality" ? (
          <>
            <div className="source-info">
              <Database size={22} />
              <div>
                <h3>{data.source.name}</h3>
                <p>{data.source.note}</p>
                <p>
                  <strong>License:</strong>{" "}
                  {data.source.license || "See original dataset terms."}
                </p>
                <a href={data.source.url} target="_blank" rel="noreferrer">
                  Visit original source
                  <ExternalLink size={13} />
                </a>
              </div>
            </div>
            <div className="quality-grid">
              {(data.quality || []).map((item, index) => (
                <div key={index}>
                  <span>{displayLabel(item.label)}</span>
                  <strong>{formatValue(item.value)}</strong>
                  <p>{item.detail}</p>
                </div>
              ))}
            </div>
          </>
        ) : (
          <div className="limitations">
            <ShieldCheck size={24} />
            <div>
              <h3>What this analysis can—and cannot—say</h3>
              <ul>
                {(data.limitations || []).map((item, index) => (
                  <li key={index}>{item}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </div>
    </section>
  );
}

function Dashboard({ project, state, retry, navigate }) {
  const data = state?.data;
  return (
    <div className="dashboard">
      <div className="dashboard-top">
        <button
          className="text-button back-button"
          onClick={() => navigate("projects")}
        >
          <ArrowLeft size={15} />
          All explorations
        </button>
        <label className="project-switch" htmlFor="project-switch">
          Project
          <select
            id="project-switch"
            value={project.slug}
            onChange={(event) => navigate(event.target.value)}
          >
            {PROJECTS.map((item) => (
              <option key={item.slug} value={item.slug}>
                {item.title}
              </option>
            ))}
          </select>
        </label>
      </div>
      <header className="dashboard-intro">
        <div>
          <span className="eyebrow">
            PERSONAL PROJECT / STUDY {project.number}
          </span>
          <h1>
            {project.title}
            <span className="heading-dot">.</span>
          </h1>
          <p>{data?.subtitle || project.subtitle}</p>
          <SourceBadge source={data?.source} />
        </div>
        {data && (
          <button
            className="button outline"
            onClick={() =>
              downloadFile(
                `${project.slug}-findings.json`,
                JSON.stringify(data, null, 2),
                "application/json",
              )
            }
          >
            <FileJson size={16} />
            Download findings
          </button>
        )}
      </header>
      {!data ? (
        <div
          className="data-state"
          role={state?.status === "error" ? "alert" : "status"}
        >
          <Database size={36} strokeWidth={1} />
          <h2>
            {state?.status === "error"
              ? "An honest pause, not a placeholder."
              : "Bringing the analysis into focus…"}
          </h2>
          <p>
            {state?.status === "error"
              ? `${state.message} No substitute or estimated metrics are displayed.`
              : "Loading the published pipeline output. Every figure comes from the source analysis."}
          </p>
          {state?.status === "error" && (
            <button
              className="button primary"
              onClick={() => retry(project.slug)}
            >
              <RefreshCw size={16} />
              Try again
            </button>
          )}
        </div>
      ) : (
        <>
          <div className="dataset-strip">
            <span>
              <Database size={14} />
              {formatValue(data.overview?.cleanRows)} clean rows
            </span>
            <span>{formatValue(data.overview?.features)} features</span>
            <span>
              <Clock3 size={14} />
              {formatValue(data.overview?.period)}
            </span>
            <span className="dataset-personal">
              Public data · independent study
            </span>
          </div>
          <section
            className="kpi-grid"
            style={{ "--kpi-cols": data.kpis.length === 6 ? 3 : 4 }}
            aria-label="Published analysis key figures"
          >
            {data.kpis.map((kpi, index) => (
              <article key={index} className="kpi-card">
                <span className="kpi-label">
                  {kpi.label}
                  <ArrowUpRight size={14} />
                </span>
                <strong>
                  {formatValue(kpi.value)}
                  {kpi.unit && <small>{kpi.unit}</small>}
                </strong>
                <p>{kpi.detail || "Published pipeline result"}</p>
              </article>
            ))}
          </section>
          <section className="insights-section">
            <div className="section-heading">
              <div>
                <span className="eyebrow">THE SIGNAL, NOT THE NOISE</span>
                <h2>What the data suggests</h2>
              </div>
              <span className="annotation">Evidence before certainty ↗</span>
            </div>
            <div className="insight-grid">
              {(data.insights || []).map((insight, index) => (
                <article key={index}>
                  <span className="insight-index">
                    {String(index + 1).padStart(2, "0")}
                  </span>
                  <div>
                    <h3>{insight.title}</h3>
                    <p>{insight.body}</p>
                  </div>
                </article>
              ))}
            </div>
          </section>
          <section className="exploration">
            <div className="section-heading">
              <div>
                <span className="eyebrow">TAKE A CLOSER LOOK</span>
                <h2>Explore the evidence</h2>
              </div>
              <span className="live-label">
                <span className="status-dot" /> Interactive EDA
              </span>
            </div>
            <div className="exploration-note">
              <ShieldCheck size={16} />
              <p>
                Chart filters affect exploratory aggregate views only. KPI
                figures and published held-out model evaluation remain
                unchanged. Use <strong>Data table</strong> for all chart values,
                or download the filtered EDA as CSV.
              </p>
            </div>
            <div className="chart-grid">
              {data.charts.map((chart) => (
                <ChartPanel
                  key={`${project.slug}-${chart.id}`}
                  chart={chart}
                  slug={project.slug}
                />
              ))}
            </div>
          </section>
          <section className="model-section">
            <div className="section-heading">
              <div>
                <span className="eyebrow">MEASURING, NOT GUESSING</span>
                <h2>Model evaluation</h2>
              </div>
              <span className="fixed-badge">
                <Check size={12} />
                Fixed published scores
              </span>
            </div>
            <ModelTable models={data.models} />
          </section>
          <Evidence key={project.slug} data={data} />
          <div className="analysis-footer">
            <span>
              Generated:{" "}
              {data.generatedAt && Number.isFinite(Date.parse(data.generatedAt))
                ? new Date(data.generatedAt).toLocaleDateString("en", {
                    year: "numeric",
                    month: "short",
                    day: "numeric",
                  })
                : "Not specified"}
            </span>
            <span>
              Educational demonstration · not a deployed business system
            </span>
          </div>
        </>
      )}
    </div>
  );
}

function About() {
  return (
    <div className="about-page">
      <section className="about-intro">
        <div>
          <span className="eyebrow">THE PERSON BEHIND THE PATTERNS</span>
          <h1>
            A curious mind.
            <br />
            <em>A practical approach.</em>
          </h1>
          <p className="about-lead">
            I’m Lovender Hellen Kweyu,
            <br />a data analyst with a builder’s instinct.
          </p>
          <p>
            I enjoy the space where analytical thinking meets useful software:
            asking better questions, working through complex data, and turning
            the results into something people can understand.
          </p>
          <div className="about-links">
            <a className="button primary" href={CV} download>
              Download my CV
              <Download size={16} />
            </a>
            <a
              className="text-button"
              href="https://github.com/lovendeer"
              target="_blank"
              rel="noreferrer"
            >
              Find me on GitHub
              <ArrowUpRight size={16} />
            </a>
          </div>
        </div>
        <div className="about-portrait">
          <Portrait />
          <span>Curiosity is the starting point.</span>
        </div>
      </section>
      <div className="about-columns">
        <section>
          <span className="eyebrow">MY PATH SO FAR</span>
          <h2>Experience & education</h2>
          <div className="timeline">
            <article>
              <span className="timeline-dot" />
              <span className="eyebrow">MAY — JULY 2025</span>
              <h3>Kenya Revenue Authority</h3>
              <p className="timeline-role">Industrial attachment</p>
              <p>
                Professional exposure through an industrial attachment at KRA.
                The personal analyses in this portfolio are separate from that
                experience and use public datasets only.
              </p>
            </article>
            <article>
              <span className="timeline-dot" />
              <span className="eyebrow">INDEPENDENT WORK</span>
              <h3>Freelance data analysis</h3>
              <p>
                Independent data analysis experience. Client details and
                engagement dates are not published; no unverified outcomes or
                performance figures are claimed.
              </p>
            </article>
            <article>
              <span className="timeline-dot" />
              <span className="eyebrow">
                GRADUATION EXPECTED · DECEMBER 2026
              </span>
              <h3>
                Jomo Kenyatta University
                <br />
                of Agriculture and Technology
              </h3>
              <p className="timeline-role">Degree coursework completed</p>
              <p>
                Coursework is complete. Graduation is expected in December 2026.
              </p>
            </article>
          </div>
        </section>
        <section className="toolkit">
          <span className="eyebrow">MY WORKING TOOLKIT</span>
          <h2>Analysis to application</h2>
          {[
            [
              "Data & analysis",
              "Python",
              "SQL",
              "Exploratory analysis",
              "Data visualisation",
              "Machine learning",
            ],
            [
              "Building for the web",
              "React",
              "JavaScript",
              "Node.js",
              "HTML & CSS",
            ],
            [
              "Working reproducibly",
              "Git & GitHub",
              "Docker",
              "Documented pipelines",
              "Model evaluation",
            ],
          ].map(([title, ...skills]) => (
            <div className="skill-group" key={title}>
              <h3>{title}</h3>
              <div>
                {skills.map((skill) => (
                  <span key={skill}>{skill}</span>
                ))}
              </div>
            </div>
          ))}
          <div className="toolkit-note">
            <FlaskConical size={22} />
            <p>
              Learning in public.
              <br />
              <strong>Building with intention.</strong>
            </p>
          </div>
        </section>
      </div>
      <Contact />
    </div>
  );
}

const validPages = [
  "overview",
  "projects",
  "about",
  ...PROJECTS.map((project) => project.slug),
];
const readPage = () =>
  validPages.includes(window.location.hash.slice(1))
    ? window.location.hash.slice(1)
    : "overview";

export default function App() {
  const [page, setPage] = useState(readPage);
  const [open, setOpen] = useState(false);
  const mainRef = useRef(null);
  const firstRender = useRef(true);
  const { states, retry } = useProjectData();
  const navigate = (value) => {
    if (window.location.hash !== `#${value}`) window.location.hash = value;
    setPage(value);
    setOpen(false);
  };
  useEffect(() => {
    const handler = () => {
      setPage(readPage());
      setOpen(false);
    };
    window.addEventListener("hashchange", handler);
    return () => window.removeEventListener("hashchange", handler);
  }, []);
  useEffect(() => {
    const title =
      PROJECTS.find((project) => project.slug === page)?.title ||
      (page === "about"
        ? "About"
        : page === "projects"
          ? "Project Lab"
          : "Data, with perspective.");
    document.title = `${title} — Lovender Kweyu`;
    if (firstRender.current) {
      firstRender.current = false;
      return;
    }
    window.scrollTo({ top: 0, behavior: "instant" });
    mainRef.current?.focus({ preventScroll: true });
  }, [page]);
  const project = PROJECTS.find((item) => item.slug === page);
  return (
    <>
      <a
        href="#main-content"
        className="skip-link"
        onClick={(event) => {
          event.preventDefault();
          mainRef.current?.focus();
        }}
      >
        Skip to main content
      </a>
      <Sidebar page={page} navigate={navigate} open={open} setOpen={setOpen} />
      <main id="main-content" className="main" tabIndex={-1} ref={mainRef}>
        <div className="topbar">
          <div className="breadcrumb">
            THE PORTFOLIO<span>/</span>
            <strong>
              {project
                ? "PROJECT LAB"
                : page === "about"
                  ? "ABOUT ME"
                  : page === "projects"
                    ? "PROJECT LAB"
                    : "OVERVIEW"}
            </strong>
          </div>
          <a href="mailto:lovenderkweyu@gmail.com" className="topbar-contact">
            <span className="status-dot" />
            Let’s build something meaningful
            <ArrowUpRight size={14} />
          </a>
        </div>
        <div className="content">
          {project ? (
            <Dashboard
              key={project.slug}
              project={project}
              state={states[project.slug]}
              retry={retry}
              navigate={navigate}
            />
          ) : page === "about" ? (
            <About />
          ) : page === "projects" ? (
            <>
              <Projects standalone states={states} navigate={navigate} />
              <Approach />
              <Contact />
            </>
          ) : (
            <>
              <Hero navigate={navigate} />
              <div className="capability-strip">
                <span>ASK BETTER QUESTIONS.</span>
                <span>
                  <span className="strip-star">✳</span> DATA ANALYSIS
                </span>
                <span>
                  <span className="strip-star">✳</span> MACHINE LEARNING
                </span>
                <span>
                  <span className="strip-star">✳</span> FULL-STACK DEVELOPMENT
                </span>
              </div>
              <Projects states={states} navigate={navigate} />
              <Approach />
              <Contact />
            </>
          )}
        </div>
        <footer className="site-footer">
          <span>© {new Date().getFullYear()} Lovender Hellen Kweyu</span>
          <span>
            Made with curiosity. Backed by data.
            <span className="footer-star">✳</span>
          </span>
        </footer>
      </main>
    </>
  );
}
