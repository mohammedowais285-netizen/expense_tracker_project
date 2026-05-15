/* ── Theme Management ───────────────────────────────────────── */
(function () {
  const saved = localStorage.getItem('fintrack-theme') || 'dark';
  document.documentElement.setAttribute('data-theme', saved);
})();

document.addEventListener('DOMContentLoaded', () => {

  // ── Theme Toggle ────────────────────────────────────────────
  const themeToggle = document.getElementById('themeToggle');
  const themeIcon   = document.getElementById('themeIcon');

  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('fintrack-theme', theme);
    if (themeIcon) {
      themeIcon.className = theme === 'dark'
        ? 'fa-solid fa-moon'
        : 'fa-solid fa-sun';
    }
  }

  const currentTheme = localStorage.getItem('fintrack-theme') || 'dark';
  applyTheme(currentTheme);

  if (themeToggle) {
    themeToggle.addEventListener('click', () => {
      const current = document.documentElement.getAttribute('data-theme');
      applyTheme(current === 'dark' ? 'light' : 'dark');
      if (window.monthlyChart)  updateChartTheme(window.monthlyChart);
      if (window.categoryChart) updateChartTheme(window.categoryChart);
    });
  }

  // ── Sidebar Toggle (mobile) ─────────────────────────────────
  const sidebarToggle = document.getElementById('sidebarToggle');
  const sidebar       = document.getElementById('sidebar');
  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener('click', () => sidebar.classList.toggle('open'));
    document.addEventListener('click', (e) => {
      if (!sidebar.contains(e.target) && !sidebarToggle.contains(e.target)) {
        sidebar.classList.remove('open');
      }
    });
  }

  // ── Set today's date on date inputs ─────────────────────────
  const today = new Date().toISOString().split('T')[0];
  document.querySelectorAll('input[type="date"]:not([value])').forEach(inp => {
    inp.value = today;
  });

  // ── Flash auto-dismiss ───────────────────────────────────────
  document.querySelectorAll('.flash').forEach(flash => {
    setTimeout(() => flash.style.opacity = '0', 4000);
    setTimeout(() => flash.remove(), 4400);
  });

  // ── Charts ──────────────────────────────────────────────────
  if (window.CHART_API) {
    loadCharts();
  }
});

// ── Chart helpers ────────────────────────────────────────────
function getThemeColors() {
  const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
  return {
    text:    isDark ? '#9499b0' : '#5a6282',
    grid:    isDark ? 'rgba(255,255,255,0.06)' : 'rgba(0,0,0,0.06)',
    surface: isDark ? '#1e2030' : '#ffffff',
  };
}

function updateChartTheme(chart) {
  const c = getThemeColors();
  if (chart.options.scales?.x) {
    chart.options.scales.x.ticks.color = c.text;
    chart.options.scales.x.grid.color  = c.grid;
    chart.options.scales.y.ticks.color = c.text;
    chart.options.scales.y.grid.color  = c.grid;
  }
  if (chart.options.plugins?.legend) {
    chart.options.plugins.legend.labels.color = c.text;
  }
  chart.update();
}

async function loadCharts() {
  try {
    const res  = await fetch(window.CHART_API);
    const data = await res.json();
    const c    = getThemeColors();

    const PALETTE = [
      '#6c63ff','#a855f7','#ec4899','#f43f5e',
      '#f97316','#f59e0b','#22c55e','#38bdf8'
    ];

    // Monthly Bar Chart
    const monthlyCtx = document.getElementById('monthlyChart');
    if (monthlyCtx) {
      window.monthlyChart = new Chart(monthlyCtx, {
        type: 'bar',
        data: {
          labels: data.months.length ? data.months : ['No Data'],
          datasets: [{
            label: 'Expenses (₹)',
            data:  data.monthly_values.length ? data.monthly_values : [0],
            backgroundColor: 'rgba(108,99,255,0.6)',
            borderColor:     '#6c63ff',
            borderWidth: 2,
            borderRadius: 8,
            borderSkipped: false,
          }]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          plugins: {
            legend: { labels: { color: c.text, font: { family: 'Inter', size: 12 } } },
            tooltip: {
              backgroundColor: '#1e2030', titleColor: '#e8eaf0', bodyColor: '#9499b0',
              callbacks: { label: ctx => ` ₹${ctx.parsed.y.toFixed(2)}` }
            }
          },
          scales: {
            x: { ticks: { color: c.text, font: { family: 'Inter' } }, grid: { color: c.grid } },
            y: { ticks: { color: c.text, font: { family: 'Inter' }, callback: v => '₹'+v }, grid: { color: c.grid } }
          }
        }
      });
    }

    // Category Doughnut Chart
    const categoryCtx = document.getElementById('categoryChart');
    if (categoryCtx) {
      window.categoryChart = new Chart(categoryCtx, {
        type: 'doughnut',
        data: {
          labels: data.categories.length ? data.categories : ['No Data'],
          datasets: [{
            data:            data.cat_values.length ? data.cat_values : [1],
            backgroundColor: PALETTE.slice(0, data.categories.length || 1),
            borderColor:     c.surface,
            borderWidth: 3,
            hoverOffset: 8,
          }]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          cutout: '68%',
          plugins: {
            legend: {
              position: 'bottom',
              labels: { color: c.text, font: { family: 'Inter', size: 11 }, padding: 14, usePointStyle: true }
            },
            tooltip: {
              backgroundColor: '#1e2030', titleColor: '#e8eaf0', bodyColor: '#9499b0',
              callbacks: { label: ctx => ` ₹${ctx.parsed.toFixed(2)}` }
            }
          }
        }
      });
    }

  } catch (err) {
    console.error('Chart load error:', err);
  }
}
