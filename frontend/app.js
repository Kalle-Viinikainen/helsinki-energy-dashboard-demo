// Adjust if your API runs on a different host/port
const API_BASE = "http://127.0.0.1:8000/api";

let overviewChart;
let cityChart;
let sectorChart;

async function fetchJSON(url) {
  const res = await fetch(url);
  if (!res.ok) {
    console.error("API error:", res.status, res.statusText);
    throw new Error(`API error: ${res.status}`);
  }
  return await res.json();
}

async function init() {
  try {
    // 1. Load years
    const yearsData = await fetchJSON(`${API_BASE}/years`);
    const years = yearsData.map((y) => y.year).sort((a, b) => a - b);

    const yearSelect = document.getElementById("yearSelect");
    const sectorYearSelect = document.getElementById("sectorYearSelect");

    years.forEach((year) => {
      const opt1 = document.createElement("option");
      opt1.value = year;
      opt1.textContent = year;
      yearSelect.appendChild(opt1);

      const opt2 = document.createElement("option");
      opt2.value = year;
      opt2.textContent = year;
      sectorYearSelect.appendChild(opt2);
    });

    // Select latest year by default
    const latestYear = years[years.length - 1];
    yearSelect.value = latestYear;
    sectorYearSelect.value = latestYear;

    // 2. Load cities/regions
    const citiesData = await fetchJSON(`${API_BASE}/cities`);
    const citySelect = document.getElementById("citySelect");

    citiesData.forEach((c) => {
      const opt = document.createElement("option");
      opt.value = c.name;
      opt.textContent = c.name;
      citySelect.appendChild(opt);
    });

    // 3. Initial render
    await renderOverview();
    await renderCityComparison();
    await renderSectorBreakdown();

    // 4. Event listeners
    yearSelect.addEventListener("change", renderCityComparison);
    sectorYearSelect.addEventListener("change", renderSectorBreakdown);
    citySelect.addEventListener("change", renderSectorBreakdown);
  } catch (err) {
    console.error("Init failed:", err);
    alert("Failed to load data from the API. Check the backend is running.");
  }
}

async function renderOverview() {
  const data = await fetchJSON(`${API_BASE}/overview`);
  const labels = data.map((d) => d.year);
  const values = data.map((d) => d.total_gwh);

  const ctx = document.getElementById("overviewChart").getContext("2d");

  if (overviewChart) overviewChart.destroy();

  overviewChart = new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "Total energy consumption (GWh)",
          data: values,
          fill: false,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      scales: {
        x: {
          title: {
            display: true,
            text: "Year",
          },
        },
        y: {
          title: {
            display: true,
            text: "GWh",
          },
          beginAtZero: false,
        },
      },
    },
  });
}

async function renderCityComparison() {
  const year = document.getElementById("yearSelect").value;
  if (!year) return;

  const data = await fetchJSON(
    `${API_BASE}/city-comparison?year=${encodeURIComponent(year)}`
  );

  const labels = data.map((d) => d.city);
  const values = data.map((d) => d.total_gwh);

  const ctx = document.getElementById("cityChart").getContext("2d");

  if (cityChart) cityChart.destroy();

  cityChart = new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: `Energy consumption in ${year} (GWh)`,
          data: values,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      indexAxis: labels.length > 3 ? "y" : "x",
      scales: {
        x: {
          title: {
            display: true,
            text: labels.length > 3 ? "GWh" : "City / region",
          },
        },
        y: {
          title: {
            display: true,
            text: labels.length > 3 ? "City / region" : "GWh",
          },
        },
      },
    },
  });
}

async function renderSectorBreakdown() {
  const year = document.getElementById("sectorYearSelect").value;
  const city = document.getElementById("citySelect").value;

  if (!year) return;

  const url = city
    ? `${API_BASE}/sector-breakdown?year=${encodeURIComponent(
        year
      )}&city=${encodeURIComponent(city)}`
    : `${API_BASE}/sector-breakdown?year=${encodeURIComponent(year)}`;

  const data = await fetchJSON(url);
  const labels = data.map((d) => d.sector);
  const values = data.map((d) => d.total_gwh);

  const ctx = document.getElementById("sectorChart").getContext("2d");

  if (sectorChart) sectorChart.destroy();

  sectorChart = new Chart(ctx, {
    type: "pie",
    data: {
      labels,
      datasets: [
        {
          label: `Sector breakdown ${year}`,
          data: values,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
    },
  });
}

// Start everything
init();
