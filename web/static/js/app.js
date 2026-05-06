const API_BASE = 'http://localhost:8000';
const api = new ApiClient(API_BASE);

let selectedDeviceId = null;
let streamPlayer = null;
let statusInterval = null;
let mapHistory = [];

// ===== Device List =====

async function loadDevices() {
    const response = await api.getDevices();
    if (response.code !== 200 || !response.data) return;

    const list = document.getElementById('device-list');
    const onlineCount = response.data.filter(d => d.status === 'online').length;
    document.getElementById('online-count').textContent = `在线: ${onlineCount}`;

    list.innerHTML = '';
    response.data.forEach(device => {
        const el = document.createElement('div');
        el.className = `device-item${device.device_id === selectedDeviceId ? ' active' : ''}`;
        el.innerHTML = `
            <div class="device-name">
                <span>${device.device_id}</span>
                <span class="device-status-dot ${device.status}"></span>
            </div>
            <div class="device-meta">
                <span>电量 ${device.battery}%</span>
                <span>${getModeText(device.mode)}</span>
            </div>
        `;
        el.addEventListener('click', () => selectDevice(device.device_id));
        list.appendChild(el);
    });

    updateApiStatus(true);
}

function selectDevice(deviceId) {
    if (selectedDeviceId === deviceId) return;
    selectedDeviceId = deviceId;
    mapHistory = [];

    document.querySelectorAll('.device-item').forEach(el => el.classList.remove('active'));
    const items = document.querySelectorAll('.device-item');
    items.forEach(el => {
        if (el.querySelector('.device-name span')?.textContent === deviceId) {
            el.classList.add('active');
        }
    });

    startStream(deviceId);
    startStatusPolling(deviceId);

    document.getElementById('video-overlay').classList.add('hidden');
    logCommand(`Selected device: ${deviceId}`, 'cmd-ok');
}

// ===== Video Stream =====

function startStream(deviceId) {
    if (streamPlayer) {
        streamPlayer.stop();
    }
    const videoEl = document.getElementById('video-player');
    streamPlayer = new StreamPlayer(videoEl, deviceId);
    streamPlayer.start();
}

// ===== Status Polling =====

function startStatusPolling(deviceId) {
    if (statusInterval) clearInterval(statusInterval);
    loadStatus(deviceId);
    statusInterval = setInterval(() => loadStatus(deviceId), 3000);
}

async function loadStatus(deviceId) {
    if (!deviceId) return;
    const response = await api.getDeviceStatus(deviceId);
    if (response.code !== 200 || !response.data) return;

    const d = response.data;
    document.getElementById('st-device').textContent = deviceId;
    document.getElementById('st-status').textContent = d.status === 'online' ? '在线' : '离线';
    document.getElementById('st-battery').textContent = `${d.battery}%`;
    document.getElementById('st-mode').textContent = getModeText(d.mode);
    document.getElementById('st-pose-x').textContent = d.pose_x?.toFixed(3) ?? '--';
    document.getElementById('st-pose-y').textContent = d.pose_y?.toFixed(3) ?? '--';
    document.getElementById('st-pose-theta').textContent = d.pose_theta != null ? `${d.pose_theta.toFixed(3)} rad` : '--';

    if (d.imu) {
        document.getElementById('st-accel').textContent = `${d.imu.accel_x?.toFixed(1)}, ${d.imu.accel_y?.toFixed(1)}, ${d.imu.accel_z?.toFixed(1)}`;
        document.getElementById('st-gyro').textContent = `${d.imu.gyro_x?.toFixed(1)}, ${d.imu.gyro_y?.toFixed(1)}, ${d.imu.gyro_z?.toFixed(1)}`;
    }

    const fill = document.getElementById('battery-fill');
    fill.style.width = `${d.battery}%`;
    fill.className = `battery-fill ${getBatteryClass(d.battery)}`;

    drawMap(d.pose_x, d.pose_y, d.pose_theta);
}

// ===== Controls =====

async function sendMove(vx, vy, w) {
    if (!selectedDeviceId) { alert('请先选择设备'); return; }
    const res = await api.sendVelocityCommand(selectedDeviceId, vx, vy, w);
    logCommand(`move vx=${vx} vy=${vy} w=${w}`, res.code === 200 ? 'cmd-ok' : 'cmd-err');
}

async function sendStop() {
    if (!selectedDeviceId) { alert('请先选择设备'); return; }
    const res = await api.sendStopCommand(selectedDeviceId);
    logCommand('STOP', res.code === 200 ? 'cmd-ok' : 'cmd-err');
}

async function sendMode() {
    if (!selectedDeviceId) { alert('请先选择设备'); return; }
    const mode = document.getElementById('mode-select').value;
    const res = await api.sendModeCommand(selectedDeviceId, mode);
    logCommand(`mode → ${mode}`, res.code === 200 ? 'cmd-ok' : 'cmd-err');
}

// ===== Command Log =====

function logCommand(text, cls = '') {
    const log = document.getElementById('cmd-log');
    const entry = document.createElement('div');
    entry.className = `cmd-entry ${cls}`;
    entry.textContent = `[${new Date().toLocaleTimeString()}] ${text}`;
    log.prepend(entry);
    while (log.children.length > 50) log.removeChild(log.lastChild);
}

// ===== 2D Map =====

function drawMap(x, y, theta) {
    const canvas = document.getElementById('map-canvas');
    const ctx = canvas.getContext('2d');
    const w = canvas.width;
    const h = canvas.height;

    ctx.fillStyle = '#0a0a1a';
    ctx.fillRect(0, 0, w, h);

    // Grid
    ctx.strokeStyle = 'rgba(0, 212, 255, 0.1)';
    ctx.lineWidth = 0.5;
    for (let i = 0; i <= w; i += 30) {
        ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i, h); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(0, i); ctx.lineTo(w, i); ctx.stroke();
    }

    // Origin cross
    ctx.strokeStyle = 'rgba(255,255,255,0.15)';
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(w / 2, 0); ctx.lineTo(w / 2, h); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, h / 2); ctx.lineTo(w, h / 2); ctx.stroke();

    if (x == null || y == null) return;

    const scale = 60;
    const cx = w / 2 + x * scale;
    const cy = h / 2 - y * scale;

    // Trail
    mapHistory.push({ x: cx, y: cy });
    if (mapHistory.length > 200) mapHistory.shift();
    if (mapHistory.length > 1) {
        ctx.strokeStyle = 'rgba(0, 212, 255, 0.4)';
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.moveTo(mapHistory[0].x, mapHistory[0].y);
        for (let i = 1; i < mapHistory.length; i++) {
            ctx.lineTo(mapHistory[i].x, mapHistory[i].y);
        }
        ctx.stroke();
    }

    // Robot triangle
    if (theta == null) theta = 0;
    const size = 10;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(-theta);
    ctx.fillStyle = '#e94560';
    ctx.beginPath();
    ctx.moveTo(size, 0);
    ctx.lineTo(-size * 0.6, -size * 0.6);
    ctx.lineTo(-size * 0.6, size * 0.6);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    // Coordinates text
    ctx.fillStyle = '#8892b0';
    ctx.font = '11px monospace';
    ctx.fillText(`(${x.toFixed(2)}, ${y.toFixed(2)})`, 8, h - 8);
}

// ===== Helpers =====

function getBatteryClass(battery) {
    if (battery > 60) return 'battery-high';
    if (battery > 30) return 'battery-medium';
    return 'battery-low';
}

function getModeText(mode) {
    const modes = {
        idle: '空闲', navigate: '导航', inspect: '巡检',
        return_home: '返回', emergency_stop: '紧急停止'
    };
    return modes[mode] || mode || '--';
}

function updateApiStatus(ok) {
    const dot = document.getElementById('conn-api');
    dot.classList.toggle('online', ok);
    dot.classList.toggle('offline', !ok);
}

// ===== Keyboard =====

let _lastKeyTime = 0;
document.addEventListener('keydown', (e) => {
    if (!selectedDeviceId) return;
    if (e.repeat) return;
    switch (e.key) {
        case 'ArrowUp':    sendMove(0.5, 0, 0); e.preventDefault(); break;
        case 'ArrowDown':  sendMove(-0.5, 0, 0); e.preventDefault(); break;
        case 'ArrowLeft':  sendMove(0, 0.5, 0); e.preventDefault(); break;
        case 'ArrowRight': sendMove(0, -0.5, 0); e.preventDefault(); break;
        case ' ':          sendStop(); e.preventDefault(); break;
    }
});

// ===== Init =====

document.addEventListener('DOMContentLoaded', () => {
    loadDevices();
    setInterval(loadDevices, 10000);
    drawMap(null, null, null);
});
