/**
 * Collaborative Whiteboard for StudyMate Video Sessions
 * Handles canvas drawing and real-time synchronization
 */

class Whiteboard {
    constructor(canvas, socket, roomId) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d');
        this.socket = socket;
        this.roomId = roomId;

        this.drawing = false;
        this.currentTool = 'pen';
        this.currentColor = '#000000';
        this.lineWidth = 2;
        this.startX = 0;
        this.startY = 0;

        this.setupCanvas();
        this.setupSocketListeners();
    }

    /**
     * Setup canvas event listeners
     */
    setupCanvas() {
        // Resize canvas to fill container
        this.resizeCanvas();
        window.addEventListener('resize', () => this.resizeCanvas());

        // Mouse events
        this.canvas.addEventListener('mousedown', (e) => this.startDrawing(e));
        this.canvas.addEventListener('mousemove', (e) => this.draw(e));
        this.canvas.addEventListener('mouseup', () => this.stopDrawing());
        this.canvas.addEventListener('mouseout', () => this.stopDrawing());

        // Touch events for mobile
        this.canvas.addEventListener('touchstart', (e) => this.startDrawing(e), { passive: false });
        this.canvas.addEventListener('touchmove', (e) => this.draw(e), { passive: false });
        this.canvas.addEventListener('touchend', () => this.stopDrawing());
    }

    /**
     * Resize canvas to container size
     */
    resizeCanvas() {
        const rect = this.canvas.parentElement.getBoundingClientRect();
        this.canvas.width = rect.width;
        this.canvas.height = rect.height;
    }

    /**
     * Setup Socket.IO listeners for whiteboard sync
     */
    setupSocketListeners() {
        this.socket.on('whiteboard-update', (data) => {
            this.applyDrawing(data.canvasData);
        });
    }

    /**
     * Start drawing
     */
    startDrawing(e) {
        e.preventDefault();
        this.drawing = true;

        const rect = this.canvas.getBoundingClientRect();
        const x = (e.clientX || e.touches[0].clientX) - rect.left;
        const y = (e.clientY || e.touches[0].clientY) - rect.top;

        this.startX = x;
        this.startY = y;

        this.ctx.beginPath();
        this.ctx.moveTo(x, y);
    }

    /**
     * Draw on canvas
     */
    draw(e) {
        if (!this.drawing) return;
        e.preventDefault();

        const rect = this.canvas.getBoundingClientRect();
        const x = (e.clientX || e.touches[0].clientX) - rect.left;
        const y = (e.clientY || e.touches[0].clientY) - rect.top;

        if (this.currentTool === 'pen') {
            this.ctx.strokeStyle = this.currentColor;
            this.ctx.lineWidth = this.lineWidth;
            this.ctx.lineCap = 'round';
            this.ctx.lineTo(x, y);
            this.ctx.stroke();
        } else if (this.currentTool === 'eraser') {
            this.ctx.clearRect(x - this.lineWidth / 2, y - this.lineWidth / 2, this.lineWidth, this.lineWidth);
        }
    }

    /**
     * Stop drawing and sync with peers
     */
    stopDrawing() {
        if (!this.drawing) return;
        this.drawing = false;

        // Send canvas data to peers
        const canvasData = this.canvas.toDataURL();
        this.socket.emit('whiteboard-update', {
            roomId: this.roomId,
            canvasData: canvasData
        });
    }

    /**
     * Apply drawing data from peer
     */
    applyDrawing(canvasData) {
        const img = new Image();
        img.onload = () => {
            this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
            this.ctx.drawImage(img, 0, 0);
        };
        img.src = canvasData;
    }

    /**
     * Set drawing tool
     */
    setTool(tool) {
        this.currentTool = tool;
    }

    /**
     * Set drawing color
     */
    setColor(color) {
        this.currentColor = color;
    }

    /**
     * Set line width
     */
    setLineWidth(width) {
        this.lineWidth = width;
    }

    /**
     * Clear canvas
     */
    clear() {
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);

        // Sync clear with peers
        const canvasData = this.canvas.toDataURL();
        this.socket.emit('whiteboard-update', {
            roomId: this.roomId,
            canvasData: canvasData
        });
    }

    /**
     * Download canvas as image
     */
    download() {
        const link = document.createElement('a');
        link.download = `whiteboard-${Date.now()}.png`;
        link.href = this.canvas.toDataURL();
        link.click();
    }
}
