class StreamPlayer {
    constructor(videoElement, deviceId) {
        this.videoElement = videoElement;
        this.container = videoElement.parentNode;
        this.deviceId = deviceId;
        this.flvPlayer = null;
        this.playing = false;
        this._fallbackId = null;
    }

    _updateVideoDot(online) {
        const dot = document.getElementById('conn-video');
        if (!dot) return;
        dot.classList.toggle('online', online);
        dot.classList.toggle('offline', !online);
    }

    async start() {
        if (this.playing) return;

        const host = location.hostname || 'localhost';
        const flvUrl = `http://${host}:80/live/${this.deviceId}.live.flv`;

        try {
            if (typeof flvjs !== 'undefined' && flvjs.isSupported()) {
                this._ensureVideoElement();
                this.flvPlayer = flvjs.createPlayer({
                    type: 'flv',
                    url: flvUrl,
                    isLive: true,
                    hasAudio: false,
                });

                this.flvPlayer.attachMediaElement(this.videoElement);
                await this.flvPlayer.load();
                this.flvPlayer.play();
                this.playing = true;
                this._updateVideoDot(true);
                console.log(`Started playing stream: ${flvUrl}`);
            } else {
                console.warn('FLV not supported, using fallback');
                this._fallbackPlay();
            }
        } catch (error) {
            console.error('Error starting stream player:', error);
            this._fallbackPlay();
        }
    }

    _ensureVideoElement() {
        if (this.videoElement.tagName === 'VIDEO') return;
        const video = document.createElement('video');
        video.id = 'video-player';
        video.autoplay = true;
        video.muted = true;
        video.playsInline = true;
        video.style.width = '100%';
        video.style.height = '100%';
        video.style.objectFit = 'contain';
        if (this.videoElement.parentNode) {
            this.videoElement.parentNode.replaceChild(video, this.videoElement);
        }
        this.videoElement = video;
    }

    _fallbackPlay() {
        this._ensureVideoElement();
        const canvas = document.createElement('canvas');
        canvas.width = 640;
        canvas.height = 480;
        const ctx = canvas.getContext('2d');
        let frameCount = 0;

        const updateFrame = () => {
            if (!this.playing) return;

            ctx.fillStyle = '#000';
            ctx.fillRect(0, 0, 640, 480);

            ctx.fillStyle = '#00ff00';
            ctx.font = '20px Arial';
            ctx.fillText(`Device: ${this.deviceId}`, 20, 40);
            ctx.fillText(`Frame: ${frameCount++}`, 20, 70);
            ctx.fillText(`Time: ${new Date().toLocaleTimeString()}`, 20, 100);

            this.videoElement.style.display = 'none';
            const img = this.container.querySelector('.fallback-img') || (() => {
                const i = document.createElement('img');
                i.className = 'fallback-img';
                i.style.width = '100%';
                i.style.height = '100%';
                i.style.objectFit = 'cover';
                this.container.appendChild(i);
                return i;
            })();
            img.src = canvas.toDataURL('image/jpeg');

            this._fallbackId = requestAnimationFrame(updateFrame);
        };

        this.playing = true;
        this._updateVideoDot(true);
        updateFrame();
    }

    stop() {
        this.playing = false;
        this._updateVideoDot(false);

        if (this._fallbackId) {
            cancelAnimationFrame(this._fallbackId);
            this._fallbackId = null;
        }

        const fallback = this.container.querySelector('.fallback-img');
        if (fallback) fallback.remove();

        if (this.flvPlayer) {
            try {
                this.flvPlayer.destroy();
                this.flvPlayer = null;
            } catch (error) {
                console.error('Error stopping flv player:', error);
            }
        }
    }
}
