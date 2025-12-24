/**
 * Chat Client for StudyMate Video Sessions
 * Handles real-time text messaging during sessions
 */

class ChatClient {
    constructor(socket, roomId, sessionId, userId, username) {
        this.socket = socket;
        this.roomId = roomId;
        this.sessionId = sessionId;
        this.userId = userId;
        this.username = username;
        this.setupListeners();
    }

    /**
     * Setup Socket.IO listeners for chat
     */
    setupListeners() {
        this.socket.on('chat-message', (data) => {
            this.displayMessage(data);
        });
    }

    /**
     * Send a chat message
     */
    sendMessage(message) {
        if (!message || !message.trim()) return;

        this.socket.emit('chat-message', {
            roomId: this.roomId,
            sessionId: this.sessionId,
            userId: this.userId,
            username: this.username,
            message: message.trim()
        });
    }

    /**
     * Display a message in the chat
     */
    displayMessage(data) {
        const chatMessages = document.getElementById('chatMessages');
        if (!chatMessages) return;

        const messageDiv = document.createElement('div');
        messageDiv.className = `chat-message ${data.userId === this.userId ? 'own-message' : ''}`;

        messageDiv.innerHTML = `
            <div class="message-header">
                <span class="message-author">${data.username}</span>
                <span class="message-time">${data.timestamp}</span>
            </div>
            <div class="message-content">${this.escapeHtml(data.message)}</div>
        `;

        chatMessages.appendChild(messageDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    /**
     * Escape HTML to prevent XSS
     */
    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    /**
     * Clear chat messages
     */
    clearChat() {
        const chatMessages = document.getElementById('chatMessages');
        if (chatMessages) {
            chatMessages.innerHTML = '';
        }
    }
}
