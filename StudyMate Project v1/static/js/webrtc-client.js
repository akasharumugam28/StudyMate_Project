/**
 * WebRTC Client for StudyMate Video Sessions
 * Handles peer-to-peer video/audio connections using WebRTC
 */

class WebRTCClient {
    constructor(roomId, userId, username) {
        this.roomId = roomId;
        this.userId = userId;
        this.username = username;
        this.socket = io();
        this.localStream = null;
        this.peerConnections = new Map();
        this.remoteStreams = new Map();

        // WebRTC configuration with STUN servers
        this.config = {
            iceServers: [
                { urls: 'stun:stun.l.google.com:19302' },
                { urls: 'stun:stun1.l.google.com:19302' },
                { urls: 'stun:stun2.l.google.com:19302' }
            ]
        };

        this.setupSocketListeners();
    }

    /**
     * Initialize local media stream (camera + microphone)
     */
    async initialize() {
        try {
            this.localStream = await navigator.mediaDevices.getUserMedia({
                video: {
                    width: { ideal: 1280 },
                    height: { ideal: 720 }
                },
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    autoGainControl: true
                }
            });

            // Display local video
            const localVideo = document.getElementById('localVideo');
            if (localVideo) {
                localVideo.srcObject = this.localStream;
                localVideo.muted = true; // Prevent echo
            }

            // Join the room
            this.socket.emit('join-room', {
                roomId: this.roomId,
                userId: this.userId,
                username: this.username
            });

            return true;
        } catch (error) {
            console.error('Error accessing media devices:', error);

            // Provide specific error messages based on the error type
            let errorMessage = 'Unable to access camera/microphone.\n\n';

            if (error.name === 'NotAllowedError' || error.name === 'PermissionDeniedError') {
                errorMessage += '❌ Camera permission denied.\n\n';
                errorMessage += 'Please:\n';
                errorMessage += '1. Grant camera/microphone permissions\n';
                errorMessage += '2. Reload the page\n';
            } else if (error.name === 'NotFoundError' || error.name === 'DevicesNotFoundError') {
                errorMessage += '❌ No camera/microphone found.\n\n';
                errorMessage += 'Please check that your device has a working camera.';
            } else if (error.name === 'NotReadableError' || error.name === 'TrackStartError') {
                errorMessage += '❌ Camera is already in use by another app.\n\n';
                errorMessage += 'Please close other apps using the camera.';
            } else if (window.location.protocol === 'http:' && window.location.hostname !== 'localhost') {
                errorMessage += '🔒 HTTPS Required for Camera Access!\n\n';
                errorMessage += '📱 On Mobile Devices:\n';
                errorMessage += '1. Use HTTPS instead of HTTP\n';
                errorMessage += `2. Go to: https://${window.location.hostname}:${window.location.port || 5000}\n`;
                errorMessage += '3. Accept security certificate warning\n';
                errorMessage += '4. Allow camera access when prompted\n\n';
                errorMessage += '💡 Mobile browsers require HTTPS for security.';
            } else {
                errorMessage += `Error: ${error.message}\n\n`;
                errorMessage += 'Please check:\n';
                errorMessage += '• Camera permissions are granted\n';
                errorMessage += '• Camera is not in use by another app\n';
                errorMessage += '• Using HTTPS (not HTTP) on mobile';
            }

            alert(errorMessage);
            return false;
        }
    }

    /**
     * Setup Socket.IO event listeners for WebRTC signaling
     */
    setupSocketListeners() {
        // When a new user joins the room
        this.socket.on('user-joined', async (data) => {
            console.log('User joined:', data.username);
            await this.createPeerConnection(data.userId, true);
            this.showNotification(`${data.username} joined the session`);
        });

        // Receive WebRTC offer
        this.socket.on('offer', async (data) => {
            await this.handleOffer(data.offer, data.fromUser);
        });

        // Receive WebRTC answer
        this.socket.on('answer', async (data) => {
            await this.handleAnswer(data.answer, data.fromUser);
        });

        // Receive ICE candidate
        this.socket.on('ice-candidate', async (data) => {
            await this.handleIceCandidate(data.candidate, data.fromUser);
        });

        // When user leaves
        this.socket.on('user-left', (data) => {
            console.log('User left:', data.username);
            this.removePeerConnection(data.userId);
            this.showNotification(`${data.username} left the session`);
        });
    }

    /**
     * Create a peer connection for a specific user
     */
    async createPeerConnection(peerId, shouldCreateOffer) {
        const peerConnection = new RTCPeerConnection(this.config);
        this.peerConnections.set(peerId, peerConnection);

        // Add local stream tracks to peer connection
        this.localStream.getTracks().forEach(track => {
            peerConnection.addTrack(track, this.localStream);
        });

        // Handle incoming remote stream
        peerConnection.ontrack = (event) => {
            const remoteStream = event.streams[0];
            this.remoteStreams.set(peerId, remoteStream);
            this.addRemoteVideo(peerId, remoteStream);
        };

        // Handle ICE candidates
        peerConnection.onicecandidate = (event) => {
            if (event.candidate) {
                this.socket.emit('ice-candidate', {
                    roomId: this.roomId,
                    candidate: event.candidate,
                    fromUser: this.userId
                });
            }
        };

        // Handle connection state changes
        peerConnection.onconnectionstatechange = () => {
            console.log(`Connection state with ${peerId}:`, peerConnection.connectionState);
        };

        // Create and send offer if we're the initiator
        if (shouldCreateOffer) {
            const offer = await peerConnection.createOffer();
            await peerConnection.setLocalDescription(offer);

            this.socket.emit('offer', {
                roomId: this.roomId,
                offer: offer,
                fromUser: this.userId,
                toUser: peerId
            });
        }

        return peerConnection;
    }

    /**
     * Handle incoming WebRTC offer
     */
    async handleOffer(offer, fromUser) {
        const peerConnection = await this.createPeerConnection(fromUser, false);
        await peerConnection.setRemoteDescription(new RTCSessionDescription(offer));

        const answer = await peerConnection.createAnswer();
        await peerConnection.setLocalDescription(answer);

        this.socket.emit('answer', {
            roomId: this.roomId,
            answer: answer,
            fromUser: this.userId,
            toUser: fromUser
        });
    }

    /**
     * Handle incoming WebRTC answer
     */
    async handleAnswer(answer, fromUser) {
        const peerConnection = this.peerConnections.get(fromUser);
        if (peerConnection) {
            await peerConnection.setRemoteDescription(new RTCSessionDescription(answer));
        }
    }

    /**
     * Handle incoming ICE candidate
     */
    async handleIceCandidate(candidate, fromUser) {
        const peerConnection = this.peerConnections.get(fromUser);
        if (peerConnection) {
            await peerConnection.addIceCandidate(new RTCIceCandidate(candidate));
        }
    }

    /**
     * Add remote video element to the grid
     */
    addRemoteVideo(peerId, stream) {
        const videoGrid = document.getElementById('videoGrid');
        if (!videoGrid) return;

        let videoContainer = document.getElementById(`video-${peerId}`);
        if (!videoContainer) {
            videoContainer = document.createElement('div');
            videoContainer.id = `video-${peerId}`;
            videoContainer.className = 'video-container';

            const video = document.createElement('video');
            video.autoplay = true;
            video.playsInline = true;
            video.srcObject = stream;

            const label = document.createElement('div');
            label.className = 'video-label';
            label.textContent = `Participant ${peerId}`;

            videoContainer.appendChild(video);
            videoContainer.appendChild(label);
            videoGrid.appendChild(videoContainer);
        }

        this.updateVideoGrid();
    }

    /**
     * Remove peer connection and video element
     */
    removePeerConnection(peerId) {
        const peerConnection = this.peerConnections.get(peerId);
        if (peerConnection) {
            peerConnection.close();
            this.peerConnections.delete(peerId);
        }

        this.remoteStreams.delete(peerId);

        const videoContainer = document.getElementById(`video-${peerId}`);
        if (videoContainer) {
            videoContainer.remove();
        }

        this.updateVideoGrid();
    }

    /**
     * Update video grid layout based on number of participants
     */
    updateVideoGrid() {
        const videoGrid = document.getElementById('videoGrid');
        if (!videoGrid) return;

        const count = videoGrid.children.length;
        let columns = 1;

        if (count <= 1) columns = 1;
        else if (count <= 4) columns = 2;
        else if (count <= 9) columns = 3;
        else columns = 4;

        videoGrid.style.gridTemplateColumns = `repeat(${columns}, 1fr)`;
    }

    /**
     * Toggle microphone on/off
     */
    toggleMicrophone() {
        if (!this.localStream) return false;

        const audioTrack = this.localStream.getAudioTracks()[0];
        if (audioTrack) {
            audioTrack.enabled = !audioTrack.enabled;
            return audioTrack.enabled;
        }
        return false;
    }

    /**
     * Toggle camera on/off
     */
    toggleCamera() {
        if (!this.localStream) return false;

        const videoTrack = this.localStream.getVideoTracks()[0];
        if (videoTrack) {
            videoTrack.enabled = !videoTrack.enabled;
            return videoTrack.enabled;
        }
        return false;
    }

    /**
     * Start screen sharing
     */
    async startScreenShare() {
        try {
            const screenStream = await navigator.mediaDevices.getDisplayMedia({
                video: {
                    cursor: 'always'
                },
                audio: false
            });

            const screenTrack = screenStream.getVideoTracks()[0];
            const videoTrack = this.localStream.getVideoTracks()[0];

            // Replace video track in all peer connections
            this.peerConnections.forEach((pc) => {
                const sender = pc.getSenders().find(s => s.track && s.track.kind === 'video');
                if (sender) {
                    sender.replaceTrack(screenTrack);
                }
            });

            // Update local video
            const localVideo = document.getElementById('localVideo');
            if (localVideo) {
                localVideo.srcObject = screenStream;
            }

            // Notify other participants
            this.socket.emit('screen-share-start', {
                roomId: this.roomId,
                userId: this.userId,
                username: this.username
            });

            // Handle screen share stop
            screenTrack.onended = () => {
                this.stopScreenShare();
            };

            return true;
        } catch (error) {
            console.error('Error starting screen share:', error);
            return false;
        }
    }

    /**
     * Stop screen sharing
     */
    async stopScreenShare() {
        const videoTrack = this.localStream.getVideoTracks()[0];

        // Replace screen track with camera track in all peer connections
        this.peerConnections.forEach((pc) => {
            const sender = pc.getSenders().find(s => s.track && s.track.kind === 'video');
            if (sender) {
                sender.replaceTrack(videoTrack);
            }
        });

        // Restore local video
        const localVideo = document.getElementById('localVideo');
        if (localVideo) {
            localVideo.srcObject = this.localStream;
        }

        // Notify other participants
        this.socket.emit('screen-share-stop', {
            roomId: this.roomId,
            userId: this.userId
        });
    }

    /**
     * Leave the session and clean up
     */
    leaveSession() {
        // Stop all tracks
        if (this.localStream) {
            this.localStream.getTracks().forEach(track => track.stop());
        }

        // Close all peer connections
        this.peerConnections.forEach((pc) => pc.close());
        this.peerConnections.clear();
        this.remoteStreams.clear();

        // Notify server
        this.socket.emit('leave-room', {
            roomId: this.roomId,
            userId: this.userId,
            username: this.username
        });

        // Disconnect socket
        this.socket.disconnect();
    }

    /**
     * Show a notification to the user
     */
    showNotification(message) {
        // Placeholder - can be enhanced with a nice toast notification
        console.log('Notification:', message);
    }
}
