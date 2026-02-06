/**
 * Frontend Logic for Multi-Agent Customer Support Chat
 * Handles API calls, UI updates, and HITL confirmations
 */

// Global state
let userId = null;
let userEmail = null;
let conversationId = null;
let isProcessing = false;
let pendingConfirmation = null;

// DOM elements
const messageInput = document.getElementById('messageInput');
const sendButton = document.getElementById('sendButton');
const messagesContainer = document.getElementById('messagesContainer');
const userEmailDisplay = document.getElementById('userEmail');
const agentBadge = document.getElementById('agentBadge');
const confirmModal = document.getElementById('confirmModal');
const confirmMessage = document.getElementById('confirmMessage');
const confirmButton = document.getElementById('confirmButton');
const cancelButton = document.getElementById('cancelButton');
const newChatButton = document.getElementById('newChatButton');
const logoutButton = document.getElementById('logoutButton');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initializeSession();
    setupEventListeners();
    setupEventListeners();
    loadConversationList();
    if (conversationId) {
        loadHistory();
    }
});

/**
 * Initialize user session from localStorage
 */
function initializeSession() {
    userId = localStorage.getItem('user_id');
    userEmail = localStorage.getItem('email');

    if (!userId || !userEmail) {
        // Redirect to login if not authenticated
        window.location.href = '/login.html';
        return;
    }

    // Display user email
    userEmailDisplay.textContent = userEmail;

    // Load conversation ID if exists
    conversationId = localStorage.getItem('conversation_id');
}

/**
 * Setup event listeners
 */
function setupEventListeners() {
    // Send message on button click
    sendButton.addEventListener('click', sendMessage);

    // Send message on Enter key
    messageInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    // HITL confirmation handlers
    confirmButton.addEventListener('click', () => handleConfirmation(true));
    cancelButton.addEventListener('click', () => handleConfirmation(false));

    // New Chat handler
    if (newChatButton) {
        newChatButton.addEventListener('click', startNewChat);
    }

    // Logout handler
    if (logoutButton) {
        logoutButton.addEventListener('click', logout);
    }
}

/**
 * Send message to the API
 */
async function sendMessage() {
    const message = messageInput.value.trim();

    if (!message || isProcessing) {
        return;
    }

    // Clear input
    messageInput.value = '';

    // Add user message to UI
    addMessageToUI('user', message);

    // Show typing indicator
    showTypingIndicator();

    // Disable input
    isProcessing = true;
    sendButton.disabled = true;

    try {
        const response = await fetch('/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                user_id: userId,
                conversation_id: conversationId,
                message: message,
                email: userEmail
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Failed to send message');
        }

        // Update conversation ID if new
        if (data.conversation_id) {
            const isNew = !conversationId;
            conversationId = data.conversation_id;
            localStorage.setItem('conversation_id', conversationId);

            if (isNew) {
                loadConversationList(); // Refresh sidebar to show new chat
            }
        }

        // Remove typing indicator
        removeTypingIndicator();

        // Add assistant response
        addMessageToUI('assistant', data.response);

        // Update agent badge
        updateAgentBadge(data.current_agent);

        // Check for HITL confirmation
        if (data.response.includes('⏸️') || data.response.includes('confirm')) {
            // This is a simplified check; in production, use a more robust indicator
            pendingConfirmation = data.conversation_id;
        }

    } catch (error) {
        console.error('Error sending message:', error);
        removeTypingIndicator();
        addMessageToUI('assistant', `❌ Error: ${error.message}`);
    } finally {
        isProcessing = false;
        sendButton.disabled = false;
        messageInput.focus();
    }
}

/**
 * Add message to UI
 */
function addMessageToUI(role, content) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;

    const timestamp = new Date().toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit'
    });

    messageDiv.innerHTML = `
        <div>
            <div class="message-content">${escapeHtml(content)}</div>
            <div class="message-timestamp">${timestamp}</div>
        </div>
    `;

    messagesContainer.appendChild(messageDiv);
    scrollToBottom();
}

/**
 * Show typing indicator
 */
function showTypingIndicator() {
    const indicator = document.createElement('div');
    indicator.className = 'message assistant';
    indicator.id = 'typingIndicator';
    indicator.innerHTML = `
        <div>
            <div class="message-content">
                <div class="typing-indicator">
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                    <div class="typing-dot"></div>
                </div>
            </div>
        </div>
    `;
    messagesContainer.appendChild(indicator);
    scrollToBottom();
}

/**
 * Remove typing indicator
 */
function removeTypingIndicator() {
    const indicator = document.getElementById('typingIndicator');
    if (indicator) {
        indicator.remove();
    }
}

/**
 * Start a new chat
 */
function startNewChat() {
    conversationId = null;
    localStorage.removeItem('conversation_id');

    // Clear messages UI (keep first welcome message if desired, or reset completely?)
    // Let's reset to just the welcome message (assistant)
    // Finding the first message (welcome)
    const welcomeMessage = messagesContainer.querySelector('.message.assistant');
    messagesContainer.innerHTML = '';
    if (welcomeMessage) {
        messagesContainer.appendChild(welcomeMessage);
    } else {
        // Fallback if welcome message lost/not present
        // (Assuming HTML structure is preserved or re-generated)
        // Reload page is easiest to reset state properly
        window.location.reload();
        return;
    }

    // Reset agent badge
    updateAgentBadge('supervisor');

    // Add system note
    addMessageToUI('assistant', '🆕 Started a new conversation.');

    // Refresh list to update active state
    loadConversationList();
}

/**
 * Update agent badge
 */
function updateAgentBadge(agentName) {
    if (!agentName) return;

    const agentIcons = {
        'FAQ_Agent': '📚',
        'Ticket_Agent': '🎫',
        'IT_Agent': '💻',
        'Booking_Agent': '📅',
        'supervisor': '🤖'
    };

    const icon = agentIcons[agentName] || '🤖';
    const displayName = agentName.replace('_', ' ');

    agentBadge.textContent = `${icon} ${displayName}`;
}

/**
 * Load conversation list for sidebar
 */
async function loadConversationList() {
    if (!userId) return;

    try {
        const response = await fetch(`/history/list/${userId}`);
        const data = await response.json();
        const listContainer = document.querySelector('.conversation-list');

        listContainer.innerHTML = ''; // Clear current

        if (data.conversations && data.conversations.length > 0) {
            data.conversations.forEach(conv => {
                const item = document.createElement('div');
                item.className = `conversation-item ${conv.conversation_id === conversationId ? 'active' : ''}`;
                item.onclick = () => loadConversation(conv.conversation_id);

                // Format date
                const date = new Date(conv.updated_at).toLocaleDateString();

                item.innerHTML = `
                    <div style="flex: 1; min-width: 0;">
                        <div style="font-weight: 500; font-size: 0.9rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${escapeHtml(conv.title)}</div>
                        <div style="font-size: 0.75rem; color: var(--text-secondary); margin-top: 0.25rem;">${date}</div>
                    </div>
                    <button class="delete-btn" onclick="event.stopPropagation(); deleteConversation('${conv.conversation_id}')" title="Delete">🗑️</button>
                `;

                listContainer.appendChild(item);
            });
        } else {
            listContainer.innerHTML = '<div style="padding: 1rem; color: var(--text-secondary); font-size: 0.9rem; text-align: center;">No history found</div>';
        }
    } catch (error) {
        console.error('Error loading conversation list:', error);
    }
}

/**
 * Delete a conversation
 */
async function deleteConversation(id) {
    if (!confirm('Are you sure you want to delete this conversation?')) {
        return;
    }

    try {
        const response = await fetch(`/history/${userId}/${id}`, {
            method: 'DELETE'
        });

        const data = await response.json();

        if (data.status === 'success') {
            // Remove from UI
            if (conversationId === id) {
                // If deleting active conversation, start new chat
                startNewChat();
            } else {
                loadConversationList();
            }
        } else {
            alert('Failed to delete conversation: ' + data.message);
        }
    } catch (error) {
        console.error('Error deleting conversation:', error);
        alert('Error deleting conversation');
    }
}

/**
 * Switch to a specific conversation
 */
function loadConversation(id) {
    if (conversationId === id) return;

    conversationId = id;
    localStorage.setItem('conversation_id', id);

    // Update active class in sidebar
    document.querySelectorAll('.conversation-item').forEach(item => {
        item.classList.remove('active');
        // We can't easily match by ID unless we store it on the element, 
        // but simple reloading the list is fine or just relying on loadConversationList re-render
    });

    loadConversationList(); // Re-render to update active state
    loadHistory(); // Load messages
}


/**
 * Load chat history
 */
async function loadHistory() {
    // Only load if we have a conversation ID
    if (!conversationId) {
        return;
    }

    try {
        const response = await fetch(`/history/${userId}?conversation_id=${conversationId}`);
        const data = await response.json();

        if (data.history && data.history.length > 0) {
            // Clear existing messages except welcome
            messagesContainer.innerHTML = messagesContainer.children[0].outerHTML;

            // Add history messages
            data.history.forEach(msg => {
                addMessageToUI(msg.role, msg.content);
            });
        }
    } catch (error) {
        console.error('Error loading history:', error);
    }
}

/**
 * Show confirmation modal
 */
function showConfirmationModal(message) {
    confirmMessage.textContent = message;
    confirmModal.classList.add('show');
}

/**
 * Handle HITL confirmation
 */
async function handleConfirmation(confirmed) {
    confirmModal.classList.remove('show');

    if (!pendingConfirmation) {
        return;
    }

    try {
        const response = await fetch(`/confirm/${pendingConfirmation}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ confirmed })
        });

        const data = await response.json();

        // Add confirmation result to UI
        const message = confirmed
            ? `✅ ${data.message || 'Action confirmed and executed'}`
            : `❌ ${data.message || 'Action canceled'}`;

        addMessageToUI('assistant', message);

        pendingConfirmation = null;

    } catch (error) {
        console.error('Error handling confirmation:', error);
        addMessageToUI('assistant', `❌ Error: ${error.message}`);
    }
}

/**
 * Scroll messages to bottom
 */
function scrollToBottom() {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML.replace(/\n/g, '<br>');
}

/**
 * Generate UUID
 */
function generateUUID() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
        const r = Math.random() * 16 | 0;
        const v = c === 'x' ? r : (r & 0x3 | 0x8);
        return v.toString(16);
    });
}

/**
 * Logout function (optional)
 */
function logout() {
    localStorage.removeItem('user_id');
    localStorage.removeItem('email');
    localStorage.removeItem('conversation_id'); // Clear current conversation logic too
    window.location.href = '/';
}
