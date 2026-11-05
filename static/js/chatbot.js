/**
 * GovForm Assistant - Chatbot JavaScript
 * Handles chat interface, message sending, and conversation flow
 */

// ============ Global Variables ============
let chatSessionId = null;
let currentFieldId = null;
let currentStep = 0;
let totalFields = 0;
let isChatComplete = false;
let isProcessing = false;

// ============ Chat Initialization ============

/**
 * Start new chat session
 */
async function startChat(formId, language = 'en') {
    try {
        showTypingIndicator();
        
        const response = await fetch('/api/chatbot/start', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                ...getAuthHeaders()
            },
            body: JSON.stringify({ form_id: formId, language })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            chatSessionId = data.session_id;
            totalFields = data.total_fields;
            currentStep = data.current_step;
            
            removeTypingIndicator();
            addBotMessage(data.message);
            
            if (data.next_question) {
                showQuestion(data.next_question);
            }
            
            updateProgress();
        } else {
            removeTypingIndicator();
            addBotMessage('Sorry, there was an error starting the chat. Please try again.');
        }
    } catch (error) {
        removeTypingIndicator();
        addBotMessage('Failed to start chat. Please try again.');
        console.error('Start chat error:', error);
    }
}

/**
 * Send message to chatbot
 */
async function sendChatMessage(message, fieldId = currentFieldId) {
    if (isProcessing || !chatSessionId) return;
    
    isProcessing = true;
    addUserMessage(message);
    clearQuickReplies();
    document.getElementById('messageInput').value = '';
    
    showTypingIndicator();
    
    try {
        const response = await fetch('/api/chatbot/message', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                ...getAuthHeaders()
            },
            body: JSON.stringify({
                session_id: chatSessionId,
                message: message,
                field_id: fieldId
            })
        });
        
        const data = await response.json();
        
        removeTypingIndicator();
        
        if (response.ok) {
            addBotMessage(data.message);
            currentStep = data.current_step;
            updateProgress();
            
            if (data.next_question && !data.is_complete) {
                currentFieldId = data.next_question.field_id;
                showQuestion(data.next_question);
            } else if (data.is_complete) {
                isChatComplete = true;
                showSummaryButton();
            }
        } else {
            addBotMessage('Sorry, there was an error. Please try again.');
        }
    } catch (error) {
        removeTypingIndicator();
        addBotMessage('Failed to send message. Please try again.');
        console.error('Send message error:', error);
    } finally {
        isProcessing = false;
    }
}

// ============ Message Display ============

/**
 * Add user message to chat
 */
function addUserMessage(text) {
    const messagesContainer = document.getElementById('chatMessages');
    
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message user';
    messageDiv.innerHTML = `
        <div class="message-avatar">
            <i class="fas fa-user"></i>
        </div>
        <div>
            <div class="message-bubble">${escapeHtml(text)}</div>
            <div class="message-time">${new Date().toLocaleTimeString()}</div>
        </div>
    `;
    
    messagesContainer.appendChild(messageDiv);
    scrollToBottom();
}

/**
 * Add bot message to chat
 */
function addBotMessage(text) {
    const messagesContainer = document.getElementById('chatMessages');
    
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message bot';
    messageDiv.innerHTML = `
        <div class="message-avatar" style="background: #667eea; color: white;">
            <i class="fas fa-robot"></i>
        </div>
        <div>
            <div class="message-bubble">${escapeHtml(text)}</div>
            <div class="message-time">${new Date().toLocaleTimeString()}</div>
        </div>
    `;
    
    messagesContainer.appendChild(messageDiv);
    scrollToBottom();
}

/**
 * Show typing indicator
 */
function showTypingIndicator() {
    const messagesContainer = document.getElementById('chatMessages');
    
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message bot';
    typingDiv.id = 'typingIndicator';
    typingDiv.innerHTML = `
        <div class="message-avatar" style="background: #667eea; color: white;">
            <i class="fas fa-robot"></i>
        </div>
        <div class="typing-indicator">
            <span class="typing-dot"></span>
            <span class="typing-dot"></span>
            <span class="typing-dot"></span>
        </div>
    `;
    
    messagesContainer.appendChild(typingDiv);
    scrollToBottom();
}

/**
 * Remove typing indicator
 */
function removeTypingIndicator() {
    document.getElementById('typingIndicator')?.remove();
}

/**
 * Show question with options
 */
function showQuestion(question) {
    currentFieldId = question.field_id;
    
    addBotMessage(question.question);
    
    if (question.options && question.options.options) {
        showQuickReplies(question.options.options);
    }
}

/**
 * Show quick reply buttons
 */
function showQuickReplies(options) {
    const container = document.getElementById('quickReplies');
    container.innerHTML = '';
    
    options.forEach(option => {
        const button = document.createElement('button');
        button.className = 'quick-reply-btn';
        button.textContent = option;
        button.onclick = () => sendChatMessage(option);
        container.appendChild(button);
    });
}

/**
 * Clear quick replies
 */
function clearQuickReplies() {
    document.getElementById('quickReplies').innerHTML = '';
}

/**
 * Show summary button
 */
function showSummaryButton() {
    const container = document.getElementById('quickReplies');
    
    const button = document.createElement('button');
    button.className = 'btn btn-success';
    button.innerHTML = '<i class="fas fa-check me-2"></i>View Summary';
    button.onclick = () => navigateTo(`/application/${chatSessionId}`);
    
    container.appendChild(button);
}

// ============ Progress ============

/**
 * Update progress bar
 */
function updateProgress() {
    const percentage = totalFields > 0 ? Math.round((currentStep / totalFields) * 100) : 0;
    
    const progressBar = document.getElementById('progressBar');
    const progressText = document.getElementById('progressText');
    
    if (progressBar) {
        progressBar.style.width = `${percentage}%`;
    }
    
    if (progressText) {
        progressText.textContent = `${percentage}%`;
    }
}

// ============ Utilities ============

/**
 * Scroll chat to bottom
 */
function scrollToBottom() {
    const container = document.getElementById('chatMessages');
    if (container) {
        container.scrollTop = container.scrollHeight;
    }
}

/**
 * Escape HTML characters
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * Load chat history
 */
async function loadChatHistory(sessionId) {
    try {
        const response = await fetch(`/api/chatbot/history/${sessionId}`, {
            headers: getAuthHeaders()
        });
        
        const data = await response.json();
        
        if (response.ok) {
            data.messages.forEach(msg => {
                if (msg.sender === 'user') {
                    addUserMessage(msg.message_text);
                } else if (msg.sender === 'bot') {
                    addBotMessage(msg.message_text);
                }
            });
        }
    } catch (error) {
        console.error('Load chat history error:', error);
    }
}

// ============ Event Listeners ============

document.addEventListener('DOMContentLoaded', function() {
    const chatForm = document.getElementById('chatForm');
    const messageInput = document.getElementById('messageInput');
    
    if (chatForm) {
        chatForm.addEventListener('submit', function(e) {
            e.preventDefault();
            
            const message = messageInput.value.trim();
            if (message) {
                sendChatMessage(message);
            }
        });
    }
    
    // Handle Enter key
    messageInput?.addEventListener('keypress', function(e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            chatForm?.dispatchEvent(new Event('submit'));
        }
    });
});