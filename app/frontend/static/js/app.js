// ==================== CONFIG ====================
// Detectar el ambiente y configurar la URL del backend
const getApiBaseUrl = () => {
    // Si está en localhost, usar el backend local
    if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
        return 'http://localhost:8000';
    }

    // Si está en Vercel, buscar la variable de ambiente o usar el mismo origen
    // Para usar un backend diferente, configura NEXT_PUBLIC_API_URL en Vercel
    if (window.BACKEND_URL) {
        return window.BACKEND_URL;
    }

    // Por defecto, intentar usar el mismo origen (funciona si backend y frontend están en el mismo dominio)
    return window.location.origin;
};

const API_BASE_URL = getApiBaseUrl();
const ENDPOINTS = {
    health: '/health',
    query: '/rag/query'
};

// Log para debugging
console.log('API Base URL:', API_BASE_URL);

// ==================== STATE ====================
let currentFilter = '';
let isLoading = false;

// ==================== DOM ELEMENTS ====================
const statusIndicator = document.getElementById('statusIndicator');
const statusDot = statusIndicator.querySelector('.status-dot');
const statusText = statusIndicator.querySelector('.status-text');
const fuenteFilter = document.getElementById('fuenteFilter');
const chatMessages = document.getElementById('chatMessages');
const chatInput = document.getElementById('chatInput');
const sendButton = document.getElementById('sendButton');
const queryItems = document.querySelectorAll('.query-item');
const sidebarToggle = document.getElementById('sidebarToggle');
const sidebar = document.getElementById('sidebar');
const sidebarOverlay = document.getElementById('sidebarOverlay');

// ==================== INIT ====================
document.addEventListener('DOMContentLoaded', () => {
    checkHealth();
    setupEventListeners();
    chatInput.focus();
});

// ==================== EVENT LISTENERS ====================
function setupEventListeners() {
    // Sidebar toggle
    if (sidebarToggle) {
        sidebarToggle.addEventListener('click', (e) => {
            e.stopPropagation();
            const isOpen = sidebar.classList.toggle('open');

            if (window.innerWidth <= 768) {
                if (isOpen) {
                    sidebarOverlay.classList.add('active');
                } else {
                    sidebarOverlay.classList.remove('active');
                }
            }
        });

        // Close sidebar when clicking overlay
        sidebarOverlay.addEventListener('click', () => {
            sidebar.classList.remove('open');
            sidebarOverlay.classList.remove('active');
        });
    }

    // Filter
    fuenteFilter.addEventListener('change', (e) => {
        currentFilter = e.target.value;
        console.log('Filtro cambiado:', currentFilter);

        // Close sidebar on mobile after selection
        if (window.innerWidth <= 768) {
            sidebar.classList.remove('open');
            sidebarOverlay.classList.remove('active');
        }
    });

    // Chat input
    chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter' && !isLoading) {
            sendMessage();
        }
    });

    sendButton.addEventListener('click', () => {
        if (!isLoading) {
            sendMessage();
        }
    });

    // Recent queries
    queryItems.forEach(item => {
        item.addEventListener('click', () => {
            const query = item.dataset.query;
            chatInput.value = query;
            sendMessage();

            // Close sidebar on mobile after selection
            if (window.innerWidth <= 768) {
                sidebar.classList.remove('open');
                sidebarOverlay.classList.remove('active');
            }
        });
    });
}

// ==================== HEALTH CHECK ====================
async function checkHealth() {
    try {
        statusDot.className = 'status-dot checking';
        statusText.textContent = 'Verificando...';

        const response = await fetch(`${API_BASE_URL}${ENDPOINTS.health}`);
        const data = await response.json();

        if (data.status === 'healthy') {
            statusDot.className = 'status-dot';
            statusText.textContent = 'Sistema activo';
            console.log('Health check:', data);
        } else {
            throw new Error('Sistema no saludable');
        }
    } catch (error) {
        statusDot.className = 'status-dot error';
        statusText.textContent = 'Sistema desconectado';
        console.error('Error en health check:', error);
    }
}

// ==================== CHAT FUNCTIONS ====================
async function sendMessage() {
    const query = chatInput.value.trim();

    if (!query) return;

    // Disable input
    isLoading = true;
    chatInput.disabled = true;
    sendButton.disabled = true;

    // Add user message
    addMessage(query, 'user');
    chatInput.value = '';

    // Show typing indicator
    const typingId = addTypingIndicator();

    try {
        // Build request
        const requestBody = {
            query: query,
            top_k: 5
        };

        // Add filter if selected
        if (currentFilter) {
            requestBody.fuente = currentFilter;
        }
        console.log('Request body que se envía al backend:', requestBody);

        // Make API call
        const response = await fetch(`${API_BASE_URL}${ENDPOINTS.query}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(requestBody)
        });

        if (!response.ok) {
            throw new Error(`Error ${response.status}: ${response.statusText}`);
        }

        const data = await response.json();

        // Remove typing indicator
        removeTypingIndicator(typingId);

        // Add bot response
        addBotResponse(data);

    } catch (error) {
        console.error('Error al enviar mensaje:', error);
        removeTypingIndicator(typingId);
        addMessage('Lo siento, hubo un error al procesar tu consulta. Por favor intenta de nuevo.', 'bot');
    } finally {
        // Re-enable input
        isLoading = false;
        chatInput.disabled = false;
        sendButton.disabled = false;
        chatInput.focus();
    }
}

function addMessage(text, type) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}-message`;

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';

    if (type === 'bot') {
        avatar.innerHTML = `
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                <rect x="3" y="11" width="18" height="10" rx="2" stroke-width="2"/>
                <circle cx="8" cy="15" r="1" fill="currentColor"/>
                <circle cx="16" cy="15" r="1" fill="currentColor"/>
                <path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2" stroke-width="2"/>
            </svg>
        `;
    } else {
        avatar.innerHTML = `
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" stroke-width="2" stroke-linecap="round"/>
                <circle cx="12" cy="7" r="4" stroke-width="2"/>
            </svg>
        `;
    }

    const content = document.createElement('div');
    content.className = 'message-content';
    content.innerHTML = `<p>${escapeHtml(text)}</p>`;

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);
    chatMessages.appendChild(messageDiv);

    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function addBotResponse(data) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message bot-message';

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.innerHTML = `
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor">
            <rect x="3" y="11" width="18" height="10" rx="2" stroke-width="2"/>
            <circle cx="8" cy="15" r="1" fill="currentColor"/>
            <circle cx="16" cy="15" r="1" fill="currentColor"/>
            <path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2" stroke-width="2"/>
        </svg>
    `;

    const content = document.createElement('div');
    content.className = 'message-content';

    // Add answer
    const answerP = document.createElement('p');
    answerP.textContent = data.answer;
    content.appendChild(answerP);

    // Add results
    if (data.results && data.results.length > 0) {
        data.results.forEach(result => {
            const resultCard = createResultCard(result);
            content.appendChild(resultCard);
        });
    }

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);
    chatMessages.appendChild(messageDiv);

    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function createResultCard(result) {
    const card = document.createElement('div');
    card.className = 'result-card';

    const header = document.createElement('div');
    header.className = 'result-header';

    const code = document.createElement('div');
    code.className = 'result-code';
    code.textContent = result.codigo_item;

    const price = document.createElement('div');
    price.className = 'result-price';
    price.textContent = formatCurrency(result.precio);

    header.appendChild(code);
    header.appendChild(price);

    const description = document.createElement('div');
    description.className = 'result-description';
    description.textContent = result.descripcion;

    const meta = document.createElement('div');
    meta.className = 'result-meta';

    const unitBadge = document.createElement('span');
    unitBadge.className = 'result-badge';
    unitBadge.textContent = result.unidad;

    const sourceBadge = document.createElement('span');
    sourceBadge.className = 'result-badge';
    sourceBadge.textContent = result.fuente;

    const scoreBadge = document.createElement('span');
    scoreBadge.className = 'result-badge';
    scoreBadge.textContent = `Relevancia: ${(result.score * 100).toFixed(0)}%`;

    meta.appendChild(unitBadge);
    meta.appendChild(sourceBadge);
    meta.appendChild(scoreBadge);

    card.appendChild(header);
    card.appendChild(description);
    card.appendChild(meta);

    return card;
}

function addTypingIndicator() {
    const id = `typing-${Date.now()}`;
    const messageDiv = document.createElement('div');
    messageDiv.id = id;
    messageDiv.className = 'message bot-message';

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.innerHTML = `
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor">
            <rect x="3" y="11" width="18" height="10" rx="2" stroke-width="2"/>
            <circle cx="8" cy="15" r="1" fill="currentColor"/>
            <circle cx="16" cy="15" r="1" fill="currentColor"/>
            <path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2" stroke-width="2"/>
        </svg>
    `;

    const content = document.createElement('div');
    content.className = 'message-content';

    const typing = document.createElement('div');
    typing.className = 'typing-indicator';
    typing.innerHTML = `
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
        <div class="typing-dot"></div>
    `;

    content.appendChild(typing);
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);
    chatMessages.appendChild(messageDiv);

    chatMessages.scrollTop = chatMessages.scrollHeight;

    return id;
}

function removeTypingIndicator(id) {
    const element = document.getElementById(id);
    if (element) {
        element.remove();
    }
}

// ==================== UTILS ====================
function formatCurrency(amount) {
    return new Intl.NumberFormat('es-CO', {
        style: 'currency',
        currency: 'COP',
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
    }).format(amount);
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
