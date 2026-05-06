class ApiClient {
    constructor(baseUrl) {
        this.baseUrl = baseUrl;
    }

    async _request(method, path, data = null) {
        const options = {
            method: method,
            headers: {
                'Content-Type': 'application/json',
            },
        };

        if (data) {
            options.body = JSON.stringify(data);
        }

        try {
            const response = await fetch(`${this.baseUrl}${path}`, options);
            if (!response.ok) {
                console.warn(`API ${method} ${path} returned ${response.status}`);
                return { code: response.status, msg: response.statusText, data: null };
            }
            return await response.json();
        } catch (error) {
            console.error(`API request failed: ${method} ${path}`, error);
            return { code: 0, msg: 'Network error', data: null };
        }
    }

    async getDevices() {
        return await this._request('GET', '/api/v1/devices/');
    }

    async getDevice(deviceId) {
        return await this._request('GET', `/api/v1/devices/${deviceId}`);
    }

    async getDeviceStatus(deviceId) {
        return await this._request('GET', `/api/v1/devices/${deviceId}/status`);
    }

    async sendCommand(deviceId, command) {
        return await this._request('POST', `/api/v1/devices/${deviceId}/command`, command);
    }

    async sendVelocityCommand(deviceId, vx, vy, w) {
        return await this._request('POST', `/api/v1/devices/${deviceId}/command/velocity`, {
            type: 'velocity',
            vx: vx,
            vy: vy,
            w: w,
        });
    }

    async sendModeCommand(deviceId, mode) {
        return await this._request('POST', `/api/v1/devices/${deviceId}/command/mode`, {
            type: 'mode',
            mode: mode,
        });
    }

    async sendStopCommand(deviceId) {
        return await this._request('POST', `/api/v1/devices/${deviceId}/command/stop`);
    }

    async getTelemetryHistory(deviceId, limit = 100) {
        return await this._request('GET', `/api/v1/devices/${deviceId}/telemetry?limit=${limit}`);
    }
}
