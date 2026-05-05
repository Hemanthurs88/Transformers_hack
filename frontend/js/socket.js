/* ============================================================
   socket.js — Socket.IO connection & event handling
   ============================================================ */

let socket = null;
let isConnected = false;

function initSocket() {
  socket = io('https://transformers-hack.onrender.com', {
    transports: ['websocket', 'polling'],
    reconnection: true,
    reconnectionDelay: 1000,
    reconnectionAttempts: 10
  });

  socket.on('connect', () => {
    isConnected = true;
    updateConnStatus(true);
    console.log('Connected to server');
  });

  socket.on('disconnect', () => {
    isConnected = false;
    updateConnStatus(false);
    updateSimStatus('stopped');
    console.log('Disconnected from server');
  });

  socket.on('connect_error', (err) => {
    isConnected = false;
    updateConnStatus(false, 'Connection failed — is the server running?');
  });

  socket.on('connected', (data) => {
    console.log('Server handshake:', data.message);
  });

  socket.on('simulation_started', (data) => {
    updateSimStatus('running');
    appendLog({ type: 'narrative', message: `🚀 Simulation started: ${data.scenario_name}`, severity: 'narrative' });
    setButtonStates(true);
  });

  socket.on('tick_update', (data) => {
    onTickUpdate(data);
  });

  socket.on('simulation_ended', (data) => {
    updateSimStatus('stopped');
    setButtonStates(false);
    showEndModal(data);
  });

  socket.on('simulation_stopped', () => {
    updateSimStatus('stopped');
    setButtonStates(false);
  });

  socket.on('simulation_paused', () => {
    updateSimStatus('paused');
    document.getElementById('btnPause').textContent = '▶ Resume';
  });

  socket.on('simulation_resumed', () => {
    updateSimStatus('running');
    document.getElementById('btnPause').textContent = '⏸ Pause';
  });

  socket.on('error', (data) => {
    appendLog({ type: 'error', message: `❌ Error: ${data.message}`, severity: 'error' });
  });
}

function updateConnStatus(connected, msg = null) {
  const dot  = document.getElementById('connDot');
  const text = document.getElementById('connText');
  if (connected) {
    dot.className = 'status-dot running';
    text.textContent = 'Connected';
  } else {
    dot.className = 'status-dot stopped';
    text.textContent = msg || 'Disconnected';
  }
}

function emitStart(scenarioId, speed) {
  if (socket && isConnected) {
    socket.emit('start_simulation', { scenario_id: scenarioId, speed: speed });
  }
}

function emitStop() {
  if (socket && isConnected) socket.emit('stop_simulation', {});
}

function emitPause() {
  if (socket && isConnected) socket.emit('pause_simulation', {});
}

function emitResume() {
  if (socket && isConnected) socket.emit('resume_simulation', {});
}

function emitSpeed(speed) {
  if (socket && isConnected) socket.emit('set_speed', { speed: speed });
}
