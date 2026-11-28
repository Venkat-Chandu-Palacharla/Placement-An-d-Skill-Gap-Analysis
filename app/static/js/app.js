document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-chart]').forEach((canvas) => {
    const config = JSON.parse(canvas.dataset.chart);
    new Chart(canvas, {
      type: config.type || 'bar',
      data: { labels: config.labels, datasets: [{
        data: config.values,
        backgroundColor: config.colors || '#3478d4',
        borderColor: config.borderColor || '#3478d4',
        borderWidth: 1,
        borderRadius: config.type === 'bar' ? 5 : 0,
        tension: 0.35,
        fill: config.type === 'line',
      }] },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: config.legend || false } },
        scales: config.type === 'doughnut' ? {} : { y: { beginAtZero: true, grid: { color: '#edf1f6' } }, x: { grid: { display: false } } },
      },
    });
  });
  document.querySelectorAll('[data-confirm]').forEach((form) => {
    form.addEventListener('submit', (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });
});
