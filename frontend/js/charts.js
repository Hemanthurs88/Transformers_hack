/* ============================================================
   charts.js — Chart.js configurations for power & health charts
   ============================================================ */

let powerChart = null;
let healthChart = null;

const AGENT_COLORS = {
  hospital:  { border: '#ef4444', bg: 'rgba(239,68,68,0.15)' },
  emergency: { border: '#f97316', bg: 'rgba(249,115,22,0.15)' },
  water:     { border: '#3b82f6', bg: 'rgba(59,130,246,0.15)' },
  powergrid: { border: '#eab308', bg: 'rgba(234,179,8,0.15)' },
  transport: { border: '#8b5cf6', bg: 'rgba(139,92,246,0.15)' },
  available: { border: '#06b6d4', bg: 'rgba(6,182,212,0.08)' }
};

const AGENT_LABELS = {
  hospital:  '🏥 Hospital',
  emergency: '🚨 Emergency',
  water:     '💧 Water',
  powergrid: '⚡ Power Grid',
  transport: '🚦 Transport',
  available: '⚡ Available'
};

const CHART_DEFAULTS = {
  responsive: true,
  maintainAspectRatio: false,
  animation: { duration: 300 },
  interaction: { mode: 'index', intersect: false },
  plugins: {
    legend: {
      position: 'top',
      labels: {
        color: '#8ba3c7',
        font: { size: 10, family: 'Inter' },
        boxWidth: 10, boxHeight: 10,
        padding: 10
      }
    },
    tooltip: {
      backgroundColor: '#111827',
      borderColor: '#1e2d47',
      borderWidth: 1,
      titleColor: '#e8f0fe',
      bodyColor: '#8ba3c7',
      padding: 10,
      callbacks: {
        label: (ctx) => ` ${ctx.dataset.label}: ${ctx.parsed.y?.toFixed(1)} ${ctx.datasetIndex === 0 && ctx.chart.canvas.id === 'healthChart' ? '%' : 'MW'}`
      }
    }
  },
  scales: {
    x: {
      ticks: { color: '#4a6080', font: { size: 9 }, maxTicksLimit: 10 },
      grid:  { color: 'rgba(30,45,71,0.5)' }
    },
    y: {
      ticks: { color: '#4a6080', font: { size: 9 } },
      grid:  { color: 'rgba(30,45,71,0.5)' }
    }
  }
};

function initCharts() {
  const powerCtx = document.getElementById('powerChart').getContext('2d');
  const healthCtx = document.getElementById('healthChart').getContext('2d');

  const emptyLabels = Array(20).fill('');

  // Power Chart
  powerChart = new Chart(powerCtx, {
    type: 'line',
    data: {
      labels: emptyLabels,
      datasets: [
        makeDataset('available', emptyLabels, 'dashed'),
        makeDataset('hospital',  emptyLabels),
        makeDataset('emergency', emptyLabels),
        makeDataset('water',     emptyLabels),
        makeDataset('powergrid', emptyLabels),
        makeDataset('transport', emptyLabels)
      ]
    },
    options: {
      ...CHART_DEFAULTS,
      plugins: {
        ...CHART_DEFAULTS.plugins,
        tooltip: {
          ...CHART_DEFAULTS.plugins.tooltip,
          callbacks: {
            label: (ctx) => ` ${ctx.dataset.label}: ${ctx.parsed.y?.toFixed(1)} MW`
          }
        }
      },
      scales: {
        ...CHART_DEFAULTS.scales,
        y: { ...CHART_DEFAULTS.scales.y, min: 0, title: { display: true, text: 'MW', color: '#4a6080', font: { size: 10 } } }
      }
    }
  });

  // Health Chart
  healthChart = new Chart(healthCtx, {
    type: 'line',
    data: {
      labels: emptyLabels,
      datasets: [
        makeDataset('hospital',  emptyLabels),
        makeDataset('emergency', emptyLabels),
        makeDataset('water',     emptyLabels),
        makeDataset('powergrid', emptyLabels),
        makeDataset('transport', emptyLabels)
      ]
    },
    options: {
      ...CHART_DEFAULTS,
      plugins: {
        ...CHART_DEFAULTS.plugins,
        tooltip: {
          ...CHART_DEFAULTS.plugins.tooltip,
          callbacks: {
            label: (ctx) => ` ${ctx.dataset.label}: ${ctx.parsed.y?.toFixed(1)}%`
          }
        }
      },
      scales: {
        ...CHART_DEFAULTS.scales,
        y: { ...CHART_DEFAULTS.scales.y, min: 0, max: 100, title: { display: true, text: '%', color: '#4a6080', font: { size: 10 } } }
      }
    }
  });
}

function makeDataset(agentId, data, style = 'solid') {
  const c = AGENT_COLORS[agentId];
  return {
    label: AGENT_LABELS[agentId],
    data: [...data],
    borderColor: c.border,
    backgroundColor: c.bg,
    borderWidth: style === 'dashed' ? 2 : 1.5,
    borderDash: style === 'dashed' ? [5, 5] : [],
    fill: true,
    tension: 0.4,
    pointRadius: 0,
    pointHoverRadius: 4
  };
}

function updatePowerChart(historyData) {
  if (!powerChart) return;
  const labels = historyData.labels;
  powerChart.data.labels = labels;

  const order = ['available', 'hospital', 'emergency', 'water', 'powergrid', 'transport'];
  order.forEach((key, i) => {
    if (powerChart.data.datasets[i]) {
      powerChart.data.datasets[i].data = historyData[key] || [];
    }
  });
  powerChart.update('none');
}

function updateHealthChart(historyData) {
  if (!healthChart) return;
  healthChart.data.labels = historyData.labels;
  const order = ['hospital', 'emergency', 'water', 'powergrid', 'transport'];
  order.forEach((key, i) => {
    if (healthChart.data.datasets[i]) {
      healthChart.data.datasets[i].data = historyData[key] || [];
    }
  });
  healthChart.update('none');
}
