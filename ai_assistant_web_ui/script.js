document.addEventListener('DOMContentLoaded', () => {
    // UI Elements
    const userInput = document.getElementById('userInput');
    const sendBtn = document.getElementById('sendBtn');
    const voiceBtn = document.getElementById('voiceBtn');
    const stopRecordingBtn = document.getElementById('stopRecordingBtn');
    const stopGenBtn = document.getElementById('stopGenBtn');
    
    const chatArea = document.getElementById('chatArea');
    const emptyScreen = document.getElementById('emptyScreen');
    const messagesContainer = document.getElementById('messagesContainer');
    const actionCards = document.querySelectorAll('.action-card-lg');
    
    const inputLeftActions = document.getElementById('inputLeftActions');
    const listeningOverlay = document.getElementById('listeningOverlay');
    const recordTimer = document.getElementById('recordTimer');
    
    const interruptBanner = document.getElementById('interruptBanner');
    const stopAskBtn = document.getElementById('stopAskBtn');
    
    const voiceControlBar = document.getElementById('voiceControlBar');
    const vcPause = document.getElementById('vcPause');
    const vcResume = document.getElementById('vcResume');
    const vcStop = document.getElementById('vcStop');
    
    const aiStatusBadge = document.getElementById('aiStatusBadge');

    // State Variables
    let currentState = 'IDLE'; // IDLE, LISTENING, THINKING, TYPING, SPEAKING
    let typingInterval = null;
    let recordInterval = null;
    let recordSeconds = 0;
    
    let currentAIWrapper = null;
    let currentFullResponse = '';
    let currentTypedLength = 0;

    // --- Python Bridge ---
    let pyBridge = null;
    if (typeof QWebChannel !== "undefined") {
        new QWebChannel(qt.webChannelTransport, function(channel) {
            pyBridge = channel.objects.pyBridge;
        });
    }

    // --- State Machine ---
    function setUIState(newState) {
        currentState = newState;
        
        userInput.style.display = 'block';
        inputLeftActions.style.display = 'flex';
        listeningOverlay.style.display = 'none';
        
        voiceBtn.style.display = 'none';
        sendBtn.style.display = 'none';
        stopRecordingBtn.style.display = 'none';
        stopGenBtn.style.display = 'none';
        
        voiceControlBar.style.display = 'none';
        interruptBanner.style.display = 'none';
        
        userInput.disabled = false;

        switch(newState) {
            case 'IDLE':
                aiStatusBadge.innerHTML = '<span class="dot"></span> Online';
                userInput.placeholder = "Ask Ra AI anything...";
                voiceBtn.style.display = 'flex';
                if (userInput.value.trim() !== '') sendBtn.style.display = 'flex';
                break;
                
            case 'LISTENING':
                aiStatusBadge.innerHTML = '<span class="dot"></span> Online';
                userInput.style.display = 'none';
                inputLeftActions.style.display = 'none';
                listeningOverlay.style.display = 'flex';
                stopRecordingBtn.style.display = 'flex';
                break;
                
            case 'THINKING':
                aiStatusBadge.innerHTML = '🧠 Thinking...';
                userInput.placeholder = "Generating response...";
                stopGenBtn.style.display = 'flex';
                break;
                
            case 'TYPING':
                aiStatusBadge.innerHTML = '⌨️ Typing...';
                userInput.placeholder = "Generating response...";
                stopGenBtn.style.display = 'flex';
                if (userInput.value.trim() !== '') interruptBanner.style.display = 'flex';
                break;
                
            case 'SPEAKING':
                aiStatusBadge.innerHTML = '🔊 Speaking...';
                userInput.placeholder = "Ra AI is speaking...";
                voiceControlBar.style.display = 'flex';
                stopGenBtn.style.display = 'flex';
                if (userInput.value.trim() !== '') interruptBanner.style.display = 'flex';
                break;
                
            case 'STOPPED':
                aiStatusBadge.innerHTML = '⏹ Stopped';
                userInput.placeholder = "Ask Ra AI anything...";
                voiceBtn.style.display = 'flex';
                setTimeout(() => setUIState('IDLE'), 2000);
                break;
        }
    }

    // --- Input Handlers ---
    userInput.addEventListener('input', function() {
        this.style.height = 'auto';
        this.style.height = (this.scrollHeight) + 'px';
        
        if (currentState === 'IDLE') {
            if (this.value.trim() !== '') {
                sendBtn.style.display = 'flex';
                voiceBtn.style.display = 'none';
            } else {
                sendBtn.style.display = 'none';
                voiceBtn.style.display = 'flex';
            }
        } else if (currentState === 'TYPING' || currentState === 'SPEAKING') {
            if (this.value.trim() !== '') {
                interruptBanner.style.display = 'flex';
            } else {
                interruptBanner.style.display = 'none';
            }
        }
    });

    userInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            if (currentState === 'IDLE') sendMessage();
        }
    });

    sendBtn.addEventListener('click', () => {
        if (currentState === 'IDLE') sendMessage();
    });

    // --- Voice Recording Logic ---
    voiceBtn.addEventListener('click', () => {
        setUIState('LISTENING');
        recordSeconds = 0;
        recordTimer.innerText = "00:00";
        
        recordInterval = setInterval(() => {
            recordSeconds++;
            const mins = String(Math.floor(recordSeconds / 60)).padStart(2, '0');
            const secs = String(recordSeconds % 60).padStart(2, '0');
            recordTimer.innerText = `${mins}:${secs}`;
        }, 1000);
    });

    stopRecordingBtn.addEventListener('click', () => {
        clearInterval(recordInterval);
        if (pyBridge) pyBridge.stop_recording();
        // The UI will be reset by Python calling startTypingResponse or something
    });

    // --- Stop Generation / Interrupt Logic ---
    function stopGeneration() {
        if (typingInterval) clearInterval(typingInterval);
        
        if (currentAIWrapper) {
            const bubble = currentAIWrapper.querySelector('.message-bubble');
            if (bubble && currentFullResponse) {
                bubble.innerHTML = formatMarkdown(currentFullResponse.substring(0, currentTypedLength)) + ' <span style="opacity:0.5;">[Stopped]</span>';
            }
            currentAIWrapper = null;
        }
        
        setUIState('STOPPED');
        if (pyBridge) pyBridge.stop_generation();
    }

    stopGenBtn.addEventListener('click', stopGeneration);
    vcStop.addEventListener('click', stopGeneration);
    
    stopAskBtn.addEventListener('click', () => {
        stopGeneration();
        sendMessage();
    });

    // --- Voice Control Logic ---
    vcPause.addEventListener('click', () => {
        vcPause.style.display = 'none';
        vcResume.style.display = 'flex';
        const pdot = voiceControlBar.querySelector('.pulse-dot');
        if (pdot) pdot.style.animationPlayState = 'paused';
    });

    vcResume.addEventListener('click', () => {
        vcResume.style.display = 'none';
        vcPause.style.display = 'flex';
        const pdot = voiceControlBar.querySelector('.pulse-dot');
        if (pdot) pdot.style.animationPlayState = 'running';
    });

    // --- Suggested Actions ---
    actionCards.forEach(card => {
        card.addEventListener('click', () => {
            const text = card.querySelector('h3').innerText;
            userInput.value = text;
            sendMessage();
        });
    });

    // --- Message Logic ---
    function sendMessage() {
        const text = userInput.value.trim();
        if (!text) return;

        if (emptyScreen.style.display !== 'none') {
            emptyScreen.style.display = 'none';
            messagesContainer.style.display = 'flex';
        }

        addMessage(text, 'user');
        
        userInput.value = '';
        userInput.style.height = 'auto';
        interruptBanner.style.display = 'none';
        
        scrollToBottom();
        setUIState('THINKING');
        
        if (pyBridge) {
            pyBridge.send_message(text);
        } else {
            console.log("pyBridge not available, message not sent.");
        }
    }

    function addMessage(text, sender) {
        const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        const wrapper = document.createElement('div');
        wrapper.className = `message-wrapper ${sender}`;
        
        const avatarContent = sender === 'ai' ? '🤖' : '<i class="fa-solid fa-user"></i>';
        
        let headerHtml = '';
        let actionHtml = '';

        if (sender === 'ai') {
            headerHtml = `<div class="message-header">🤖 Ra AI Assistant</div>`;
            actionHtml = `
                <div class="message-actions-bar">
                    <span class="msg-time">${time}</span>
                    <button class="msg-action-btn" title="Copy"><i class="fa-regular fa-copy"></i> Copy</button>
                    <button class="msg-action-btn" title="Read Aloud"><i class="fa-solid fa-volume-high"></i> Read</button>
                    <button class="msg-action-btn" title="Regenerate"><i class="fa-solid fa-rotate-right"></i> Retry</button>
                    <button class="msg-action-btn" title="Like"><i class="fa-regular fa-thumbs-up"></i></button>
                    <button class="msg-action-btn" title="Dislike"><i class="fa-regular fa-thumbs-down"></i></button>
                </div>
            `;
        } else {
            actionHtml = `
                <div class="message-actions-bar">
                    <span class="msg-time">${time}</span>
                </div>
            `;
        }

        wrapper.innerHTML = `
            <div class="message-avatar">${avatarContent}</div>
            <div class="message-content-box">
                ${headerHtml}
                <div class="message-bubble">${sender === 'user' ? formatMarkdown(text) : ''}</div>
                ${actionHtml}
            </div>
        `;
        
        messagesContainer.appendChild(wrapper);
        return wrapper;
    }

    function formatMarkdown(text) {
        return text
            .replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>')
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.*?)\*/g, '<em>$1</em>')
            .replace(/\n/g, '<br>');
    }

    // Expose functions to Python
    window.setAiThinking = function() {
        setUIState('THINKING');
    }

    window.startTypingResponse = function(text, isVoice) {
        setUIState(isVoice ? 'SPEAKING' : 'TYPING');
        currentFullResponse = text;
        currentTypedLength = 0;
        currentAIWrapper = addMessage('', 'ai');
        
        const bubble = currentAIWrapper.querySelector('.message-bubble');
        
        typingInterval = setInterval(() => {
            if (currentTypedLength < currentFullResponse.length) {
                currentTypedLength += 1; 
                bubble.innerHTML = formatMarkdown(currentFullResponse.substring(0, currentTypedLength)) + '<span style="border-right: 2px solid var(--accent-emerald); padding-right: 2px; animation: pulse 1s infinite;"></span>';
                scrollToBottom();
            } else {
                clearInterval(typingInterval);
                bubble.innerHTML = formatMarkdown(currentFullResponse);
                setUIState('IDLE');
                currentAIWrapper = null;
            }
        }, 15); // very fast typing
    }
    
    window.addSystemMessage = function(text, isError) {
        const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        const wrapper = document.createElement('div');
        wrapper.className = `message-wrapper ai`;
        
        const color = isError ? '#FF3B30' : '#10B981';
        
        wrapper.innerHTML = `
            <div class="message-avatar">🤖</div>
            <div class="message-content-box">
                <div class="message-header">System</div>
                <div class="message-bubble" style="color: ${color}; border: 1px solid ${color};">${text}</div>
            </div>
        `;
        messagesContainer.appendChild(wrapper);
        scrollToBottom();
        setUIState('IDLE');
    }
    
    window.setVoiceInputText = function(text) {
        userInput.value = text;
        sendMessage();
    }
    
    window.stopRecordingUI = function() {
        clearInterval(recordInterval);
        setUIState('IDLE');
    }

    function scrollToBottom() {
        chatArea.scrollTo({
            top: chatArea.scrollHeight,
            behavior: 'smooth'
        });
    }

    // Initialize UI
    setUIState('IDLE');
});
