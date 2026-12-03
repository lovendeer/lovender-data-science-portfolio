import { useCallback, useEffect, useState } from "react";

export const PROJECTS = [
  {
    slug: "retail",
    number: "01",
    title: "Retail Intelligence",
    subtitle: "Finding the story behind the basket.",
    domain: "Commerce & customer behaviour",
    icon: "retail",
    color: "teal",
    description:
      "From transactions to patterns. Exploring purchasing behaviour and the signals that make retail data useful.",
    tags: ["Customer analytics", "Segmentation"],
  },
  {
    slug: "mobility",
    number: "02",
    title: "Mobility Forecast",
    subtitle: "Understanding a city in motion.",
    domain: "Urban mobility & time series",
    icon: "mobility",
    color: "blue",
    description:
      "Making sense of demand over time. Exploring the rhythms of bike sharing through real public data.",
    tags: ["Time series", "Demand modelling"],
  },
  {
    slug: "churn",
    number: "03",
    title: "Retention Lab",
    subtitle: "Looking beyond the goodbye.",
    domain: "Telecom & predictive analytics",
    icon: "churn",
    color: "amber",
    description:
      "Investigating customer churn, testing predictive models, and keeping evaluation honest and interpretable.",
    tags: ["Classification", "Model evaluation"],
  },
];

export function useProjectData() {
  const [states, setStates] = useState({});
  const [attempts, setAttempts] = useState({});
  const retry = useCallback(
    (slug) =>
      setAttempts((previous) => ({
        ...previous,
        [slug]: (previous[slug] || 0) + 1,
      })),
    [],
  );
  useEffect(() => {
    const controller = new AbortController();
    PROJECTS.forEach(async ({ slug }) => {
      setStates((previous) => ({ ...previous, [slug]: { status: "loading" } }));
      try {
        const response = await fetch(
          `${import.meta.env.BASE_URL}data/${slug}.json`,
          { signal: controller.signal, cache: "no-cache" },
        );
        if (!response.ok)
          throw new Error("The analysis file is not available right now.");
        const data = await response.json();
        if (
          data.slug !== slug ||
          !Array.isArray(data.charts) ||
          !Array.isArray(data.kpis) ||
          !data.source?.name
        )
          throw new Error(
            "The analysis file does not match the expected format.",
          );
        if (!controller.signal.aborted)
          setStates((previous) => ({
            ...previous,
            [slug]: { status: "ready", data },
          }));
      } catch (error) {
        if (error.name !== "AbortError")
          setStates((previous) => ({
            ...previous,
            [slug]: {
              status: "error",
              message:
                error instanceof SyntaxError
                  ? "The published analysis file could not be read."
                  : error.message,
            },
          }));
      }
    });
    return () => controller.abort();
  }, [attempts]);
  return { states, retry };
}

export function formatValue(value) {
  if (value === null || value === undefined) return "Not provided";
  if (typeof value === "number")
    return new Intl.NumberFormat("en", { maximumFractionDigits: 3 }).format(
      value,
    );
  return String(value);
}

export function displayLabel(key) {
  const known = {
    rocAuc: "ROC AUC",
    prAuc: "PR AUC",
    averagePrecision: "Average precision (AP)",
    f1: "F1",
    churnPct: "Churn (%)",
    observedChurnPct: "Observed churn (%)",
    apDecrease: "AP decrease",
  };
  if (known[key]) return known[key];
  const words = String(key)
    .replace(/([a-z\d])([A-Z])/g, "$1 $2")
    .replaceAll("_", " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}

export function downloadFile(name, content, type) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function toCsv(data, keys) {
  // Prevent spreadsheet software from interpreting source strings as formulas.
  const cell = (value) => {
    const text = value == null ? "" : String(value);
    const safe =
      typeof value === "string" && /^[=+@\-\t\r]/.test(text)
        ? `'${text}`
        : text;
    return `"${safe.replaceAll('"', '""')}"`;
  };
  return [keys, ...data.map((row) => keys.map((key) => row[key]))]
    .map((row) => row.map(cell).join(","))
    .join("\r\n");
}
