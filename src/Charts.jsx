import { useId, useMemo, useState } from "react";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";
import {
  Download,
  ChartNoAxesCombined,
  Table2,
  RotateCcw,
  SlidersHorizontal,
} from "lucide-react";
import { downloadFile, formatValue, displayLabel, toCsv } from "./data.js";

const COLORS = [
  "#2c766a",
  "#b8792d",
  "#527aa0",
  "#955c76",
  "#667847",
  "#706fa4",
];
const resolveSeries = (chart) =>
  [...new Set(chart.series?.length ? chart.series : [chart.yKey])].filter(
    Boolean,
  );

export function DataChart({
  chart,
  data = chart.data,
  series = resolveSeries(chart),
  compact = false,
}) {
  const props = {
    data,
    margin: compact
      ? { top: 12, right: 8, bottom: 0, left: -28 }
      : { top: 12, right: 18, bottom: 14, left: 2 },
  };
  const colorFor = (key) =>
    COLORS[resolveSeries(chart).indexOf(key) % COLORS.length];
  const axes = (
    <>
      <CartesianGrid strokeDasharray="3 5" vertical={false} stroke="#e4e5dd" />
      <XAxis
        dataKey={chart.xKey}
        type={chart.type === "scatter" ? "number" : "category"}
        tick={{ fontSize: compact ? 10 : 11, fill: "#6a7773" }}
        tickLine={false}
        axisLine={false}
        minTickGap={24}
        tickFormatter={(value) =>
          String(value).length > 18 ? `${String(value).slice(0, 16)}…` : value
        }
      />
      <YAxis
        dataKey={chart.type === "scatter" ? chart.yKey : undefined}
        type="number"
        tick={{ fontSize: 10, fill: "#6a7773" }}
        tickLine={false}
        axisLine={false}
        width={60}
        tickFormatter={(value) =>
          new Intl.NumberFormat("en", {
            notation: "compact",
            maximumFractionDigits: Math.abs(value) < 1 ? 3 : 1,
          }).format(value)
        }
      />
    </>
  );
  const tooltip = (
    <Tooltip
      contentStyle={{
        background: "#fffef9",
        border: "1px solid #d7ddd3",
        borderRadius: 10,
        fontSize: 12,
        color: "#172b2a",
      }}
      formatter={(value, key) => [formatValue(value), key]}
    />
  );
  let graphic;
  if (chart.type === "bar")
    graphic = (
      <BarChart {...props}>
        {axes}
        {tooltip}
        {!compact && <Legend wrapperStyle={{ fontSize: 11 }} />}
        {series.map((key) => (
          <Bar
            key={key}
            dataKey={key}
            name={displayLabel(key)}
            fill={colorFor(key)}
            radius={[3, 3, 0, 0]}
            maxBarSize={42}
            isAnimationActive={false}
          />
        ))}
      </BarChart>
    );
  else if (chart.type === "scatter")
    graphic = (
      <ScatterChart {...props}>
        {axes}
        {tooltip}
        {!compact && <Legend wrapperStyle={{ fontSize: 11 }} />}
        {series.map((key) => (
          <Scatter
            key={key}
            data={data.map((row) => ({ ...row, [chart.yKey]: row[key] }))}
            name={displayLabel(key)}
            fill={colorFor(key)}
            isAnimationActive={false}
          />
        ))}
      </ScatterChart>
    );
  else
    graphic = (
      <LineChart {...props}>
        {axes}
        {tooltip}
        {!compact && <Legend wrapperStyle={{ fontSize: 11 }} />}
        {series.map((key) => (
          <Line
            key={key}
            type="monotone"
            dataKey={key}
            name={displayLabel(key)}
            stroke={colorFor(key)}
            strokeWidth={compact ? 2 : 2.4}
            dot={data.length < 25 && !compact ? { r: 2 } : false}
            connectNulls={false}
            isAnimationActive={false}
          />
        ))}
      </LineChart>
    );
  return (
    <div
      className={compact ? "mini-chart" : "chart-canvas"}
      role="img"
      aria-label={`${chart.title}. ${data.length} aggregate observations. ${compact ? "Open the project to explore the data." : "Use the Data table button for the full accessible values."}`}
    >
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        {graphic}
      </ResponsiveContainer>
    </div>
  );
}

export function ChartPanel({ chart, slug }) {
  const id = useId();
  const available = useMemo(() => resolveSeries(chart), [chart]);
  const [selected, setSelected] = useState(available);
  const [mode, setMode] = useState("chart");
  const [category, setCategory] = useState("all");
  const [range, setRange] = useState("all");
  const [filters, setFilters] = useState(false);
  const data = Array.isArray(chart.data) ? chart.data : [];
  const categories = [...new Set(data.map((row) => String(row[chart.xKey])))];
  const visible = data
    .filter((row) => category === "all" || String(row[chart.xKey]) === category)
    .slice(0, range === "all" ? undefined : Number(range));
  const keys = [...new Set([chart.xKey, ...selected])];
  const reset = () => {
    setCategory("all");
    setRange("all");
    setSelected(available);
  };
  return (
    <section className="chart-panel" aria-labelledby={`${id}-title`}>
      <header className="chart-heading">
        <div>
          <span className="eyebrow">
            {chart.type === "scatter"
              ? "Relationship"
              : chart.type === "line"
                ? "Trend analysis"
                : "Distribution"}
          </span>
          <h3 id={`${id}-title`}>{chart.title}</h3>
        </div>
        <button
          className="icon-button"
          aria-label={`Filter ${chart.title}`}
          aria-expanded={filters}
          aria-controls={`${id}-filters`}
          onClick={() => setFilters(!filters)}
        >
          <SlidersHorizontal size={17} />
        </button>
      </header>
      <div className="chart-tools">
        <div className="segmented" aria-label={`${chart.title} display`}>
          <button
            aria-pressed={mode === "chart"}
            onClick={() => setMode("chart")}
          >
            <ChartNoAxesCombined size={13} /> Chart
          </button>
          <button
            aria-pressed={mode === "table"}
            onClick={() => setMode("table")}
          >
            <Table2 size={13} /> Data table
          </button>
        </div>
        <button
          className="text-button csv-button"
          onClick={() =>
            downloadFile(
              `${slug}-${chart.id}-filtered-eda.csv`,
              toCsv(visible, keys),
              "text/csv;charset=utf-8",
            )
          }
        >
          <Download size={14} /> CSV
        </button>
      </div>
      {filters && (
        <div id={`${id}-filters`} className="chart-filters">
          <p>Exploratory view only. Model evaluation stays fixed.</p>
          <div className="filter-selects">
            <label htmlFor={`${id}-category`}>
              Category / x value
              <select
                id={`${id}-category`}
                value={category}
                onChange={(event) => setCategory(event.target.value)}
              >
                <option value="all">All values</option>
                {categories.map((value) => (
                  <option key={value} value={value}>
                    {value}
                  </option>
                ))}
              </select>
            </label>
            <label htmlFor={`${id}-range`}>
              Observation range
              <select
                id={`${id}-range`}
                value={range}
                onChange={(event) => setRange(event.target.value)}
              >
                <option value="all">All observations</option>
                <option value="10">First 10</option>
                <option value="25">First 25</option>
                <option value="50">First 50</option>
              </select>
            </label>
          </div>
          <fieldset>
            <legend>Visible series</legend>
            {available.map((key) => (
              <label className="check-label" key={key}>
                <input
                  type="checkbox"
                  checked={selected.includes(key)}
                  onChange={() =>
                    setSelected((previous) =>
                      previous.includes(key)
                        ? previous.filter((item) => item !== key)
                        : [...previous, key],
                    )
                  }
                />
                {displayLabel(key)}
              </label>
            ))}
          </fieldset>
          <button className="text-button" onClick={reset}>
            <RotateCcw size={13} /> Reset filters
          </button>
        </div>
      )}
      {!selected.length ? (
        <div className="chart-empty" role="status">
          Select at least one series to explore this chart.
        </div>
      ) : !visible.length ? (
        <div className="chart-empty" role="status">
          No observations match this view.
        </div>
      ) : mode === "chart" ? (
        <DataChart chart={chart} data={visible} series={selected} />
      ) : (
        <div
          className="table-scroll chart-table"
          tabIndex={0}
          role="region"
          aria-label={`${chart.title} data`}
        >
          <table>
            <caption className="sr-only">
              {chart.title} — filtered aggregate observations
            </caption>
            <thead>
              <tr>
                {keys.map((key) => (
                  <th key={key} scope="col">
                    {displayLabel(key)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {visible.map((row, index) => (
                <tr key={index}>
                  {keys.map((key) => (
                    <td key={key}>{formatValue(row[key])}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <footer className="chart-foot">
        <p>
          {chart.note ||
            `Aggregate ${chart.xKey} and ${chart.yKey} observations from the source dataset.`}
        </p>
        <span aria-live="polite">
          {visible.length} / {data.length} observations
          {category !== "all" ||
          range !== "all" ||
          selected.length !== available.length
            ? " · filtered EDA"
            : ""}
        </span>
      </footer>
    </section>
  );
}
