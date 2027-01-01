"use strict";
document.querySelectorAll(".toast").forEach((el) => bootstrap.Toast.getOrCreateInstance(el).show());

// O'chirish tugmalari: modal oyna orqali POST
document.addEventListener("click", (event) => {
  const link = event.target.closest("[data-confirm]");
  if (!link) return;
  event.preventDefault();
  document.getElementById("confirmText").textContent = link.dataset.confirm;
  document.getElementById("confirmForm").action = link.getAttribute("href");
  bootstrap.Modal.getOrCreateInstance(document.getElementById("confirmModal")).show();
});

document.querySelector("[data-all-present]")?.addEventListener("click", () => {
  document.querySelectorAll('select[name$="-status"]').forEach((select) => {
    if (!select.value) select.value = "present";
  });
});

document.querySelector("[data-print]")?.addEventListener("click", () => window.print());

const chat = document.querySelector("[data-scroll-bottom]");
if (chat) chat.scrollTop = chat.scrollHeight;

const source = document.getElementById("chart-data");
if (source && window.Chart) {
  const data = JSON.parse(source.textContent);
  const palette = ["#4F46E5", "#14B8A6", "#F59E0B", "#F43F5E", "#0EA5E9", "#8B5CF6", "#84CC16"];
  Chart.defaults.color = "#475569";
  document.querySelectorAll("canvas[data-chart]").forEach((canvas) => {
    const item = data[canvas.dataset.chart];
    const type = canvas.dataset.type;
    const round = type === "doughnut";
    new Chart(canvas, {
      type,
      data: {
        labels: item.labels,
        datasets: [{
          label: canvas.dataset.label,
          data: item.values,
          backgroundColor: round ? palette : type === "line" ? "rgba(79,70,229,.12)" : "#14B8A6",
          borderColor: type === "line" ? "#4F46E5" : "#fff",
          borderWidth: type === "bar" ? 0 : 2,
          borderRadius: type === "bar" ? 8 : 0,
          fill: type === "line",
          tension: 0.35,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: round, position: "bottom" } },
        scales: round ? {} : { y: { beginAtZero: true, ticks: { precision: 0 } }, x: { grid: { display: false } } },
      },
    });
  });
}
