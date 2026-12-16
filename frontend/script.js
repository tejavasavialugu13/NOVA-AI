
/* =========================================================
   NOVA AI 2.0
   File: frontend/script.js

   Frontend application controller:
   - Chat and conversation history
   - Conversation management
   - Smart Memory
   - Document and image analysis
   - Camera capture
   - Voice input and output
   - Language selection
   - TXT and PDF export
   ========================================================= */

"use strict";

/* =========================================================
   CONFIGURATION
   ========================================================= */

const API_BASE = "/api";

const MAX_MESSAGE_LENGTH = 12000;

const LANGUAGE_CONFIG = {
    auto: {
        name: "Auto",
        locale: "en-IN"
    },
    en: {
        name: "English",
        locale: "en-IN"
    },
    te: {
        name: "Telugu",
        locale: "te-IN"
    },
    hi: {
        name: "Hindi",
        locale: "hi-IN"
    },
    ta: {
        name: "Tamil",
        locale: "ta-IN"
    },
    kn: {
        name: "Kannada",
        locale: "kn-IN"
    },
    ml: {
        name: "Malayalam",
        locale: "ml-IN"
    }
};

const STORAGE_KEYS = {
    conversation: "nova_active_conversation_id",
    language: "nova_response_language",
    voiceOutput: "nova_voice_output_enabled"
};


/* =========================================================
   APPLICATION STATE
   ========================================================= */

const state = {
    activeConversationId: null,
    conversations: [],
    messages: [],

    isGenerating: false,
    abortController: null,

    selectedLanguage: "auto",

    voiceOutputEnabled: false,
    speechRecognition: null,
    isListening: false,

    cameraStream: null,
    cameraFacingMode: "environment",

    selectedDocument: null,
    selectedImage: null,

    memories: [],
    memoryActionId: null,

    notificationTimeout: null,
    currentMenuConversationId: null
};


/* =========================================================
   DOM ELEMENTS
   ========================================================= */

const elements = {
    sidebar: document.getElementById("sidebar"),
    sidebarOverlay: document.getElementById("sidebarOverlay"),
    menuBtn: document.getElementById("menuBtn"),
    closeSidebarBtn: document.getElementById("closeSidebarBtn"),

    newChatBtn: document.getElementById("newChatBtn"),
    conversationList: document.getElementById("conversationList"),

    memoryManagementBtn: document.getElementById("memoryManagementBtn"),
    memoryModal: document.getElementById("memoryModal"),
    closeMemoryModal: document.getElementById("closeMemoryModal"),
    memoryCount: document.getElementById("memoryCount"),
    refreshMemoriesBtn: document.getElementById("refreshMemoriesBtn"),
    memorySearch: document.getElementById("memorySearch"),
    memoryList: document.getElementById("memoryList"),

    responseLanguage: document.getElementById("responseLanguage"),

    modelStatusDot: document.getElementById("modelStatusDot"),
    modelStatusText: document.getElementById("modelStatusText"),

    welcomeScreen: document.getElementById("welcomeScreen"),
    messagesContainer: document.getElementById("messagesContainer"),
    typingIndicator: document.getElementById("typingIndicator"),

    messageInput: document.getElementById("messageInput"),
    characterCount: document.getElementById("characterCount"),

    attachFileBtn: document.getElementById("attachFileBtn"),
    attachImageBtn: document.getElementById("attachImageBtn"),
    cameraBtn: document.getElementById("cameraBtn"),
    micBtn: document.getElementById("micBtn"),

    documentInput: document.getElementById("documentInput"),
    imageInput: document.getElementById("imageInput"),

    attachmentPreview: document.getElementById("attachmentPreview"),

    sendBtn: document.getElementById("sendBtn"),
    stopBtn: document.getElementById("stopBtn"),

    cameraModal: document.getElementById("cameraModal"),
    cameraVideo: document.getElementById("cameraVideo"),
    cameraCanvas: document.getElementById("cameraCanvas"),
    cameraPlaceholder: document.getElementById("cameraPlaceholder"),
    closeCameraBtn: document.getElementById("closeCameraBtn"),
    switchCameraBtn: document.getElementById("switchCameraBtn"),
    capturePhotoBtn: document.getElementById("capturePhotoBtn"),

    notification: document.getElementById("notification"),
    notificationMessage: document.getElementById("notificationMessage")
};


/* =========================================================
   API HELPERS
   ========================================================= */

async function apiRequest(endpoint, options = {}) {
    const controller = options.controller || null;

    const requestOptions = {
        method: options.method || "GET",
        headers: options.headers || {},
        body: options.body,
        signal: controller ? controller.signal : undefined
    };

    if (
        requestOptions.body &&
        !(requestOptions.body instanceof FormData) &&
        typeof requestOptions.body !== "string"
    ) {
        requestOptions.headers["Content-Type"] = "application/json";
        requestOptions.body = JSON.stringify(requestOptions.body);
    }

    let response;

    try {
        response = await fetch(`${API_BASE}${endpoint}`, requestOptions);
    } catch (error) {
        if (error.name === "AbortError") {
            throw error;
        }

        throw new Error(
            "Unable to connect to NOVA. Check whether the backend is running."
        );
    }

    let result;

    try {
        result = await response.json();
    } catch {
        throw new Error("The server returned an invalid response.");
    }

    if (!response.ok || result.success === false) {
        throw new Error(
            result.error ||
            result.message ||
            `Request failed with status ${response.status}.`
        );
    }

    return result.data !== undefined ? result.data : result;
}


function getErrorMessage(error) {
    return error?.message || "An unexpected error occurred.";
}


/* =========================================================
   NOTIFICATIONS
   ========================================================= */

function showNotification(message, duration = 3000) {
    if (!elements.notification || !elements.notificationMessage) {
        return;
    }

    clearTimeout(state.notificationTimeout);

    elements.notificationMessage.textContent = message;

    elements.notification.classList.add("show");

    state.notificationTimeout = setTimeout(() => {
        elements.notification.classList.remove("show");
    }, duration);
}


/* =========================================================
   INITIALIZATION
   ========================================================= */

document.addEventListener("DOMContentLoaded", initializeNOVA);


async function initializeNOVA() {
    loadSavedSettings();

    registerEventListeners();

    configureMarkdown();

    updateCharacterCount();

    renderAttachmentPreview();

    await checkSystemStatus();

    await loadConversations();

    initializeVoiceRecognition();

    await loadSavedConversation();

    console.info("NOVA AI 2.0 initialized.");
}


function loadSavedSettings() {
    try {
        const savedLanguage = localStorage.getItem(STORAGE_KEYS.language);

        if (
            savedLanguage &&
            Object.prototype.hasOwnProperty.call(
                LANGUAGE_CONFIG,
                savedLanguage
            )
        ) {
            state.selectedLanguage = savedLanguage;
        }

        const savedVoice = localStorage.getItem(STORAGE_KEYS.voiceOutput);

        state.voiceOutputEnabled = savedVoice === "true";

    } catch (error) {
        console.warn("Could not load saved settings:", error);
    }

    if (elements.responseLanguage) {
        elements.responseLanguage.value = state.selectedLanguage;
    }
}


function configureMarkdown() {
    if (typeof marked !== "undefined") {
        marked.setOptions({
            gfm: true,
            breaks: true
        });
    }
}


/* =========================================================
   EVENT LISTENERS
   ========================================================= */

function registerEventListeners() {
    elements.newChatBtn?.addEventListener("click", createNewChat);

    elements.sendBtn?.addEventListener("click", sendMessage);

    elements.stopBtn?.addEventListener("click", stopGeneration);

    elements.messageInput?.addEventListener("input", () => {
        updateCharacterCount();
        autoResizeInput();
    });

    elements.messageInput?.addEventListener("keydown", handleInputKeydown);

    elements.attachFileBtn?.addEventListener("click", () => {
        elements.documentInput?.click();
    });

    elements.attachImageBtn?.addEventListener("click", () => {
        elements.imageInput?.click();
    });

    elements.documentInput?.addEventListener("change", handleDocumentSelection);

    elements.imageInput?.addEventListener("change", handleImageSelection);

    elements.cameraBtn?.addEventListener("click", openCamera);

    elements.micBtn?.addEventListener("click", toggleVoiceInput);

    elements.responseLanguage?.addEventListener("change", handleLanguageChange);

    elements.menuBtn?.addEventListener("click", openSidebar);

    elements.closeSidebarBtn?.addEventListener("click", closeSidebar);

    elements.sidebarOverlay?.addEventListener("click", closeSidebar);

    elements.memoryManagementBtn?.addEventListener("click", openMemoryModal);

    elements.closeMemoryModal?.addEventListener("click", closeMemoryModal);

    elements.refreshMemoriesBtn?.addEventListener("click", loadMemories);

    elements.memorySearch?.addEventListener("input", handleMemorySearch);

    elements.closeCameraBtn?.addEventListener("click", closeCamera);

    elements.switchCameraBtn?.addEventListener("click", switchCamera);

    elements.capturePhotoBtn?.addEventListener("click", capturePhoto);

    document.querySelectorAll(".suggestion-card").forEach(card => {
        card.addEventListener("click", () => {
            const prompt = card.dataset.prompt;

            if (!prompt) return;

            elements.messageInput.value = prompt;

            updateCharacterCount();
            autoResizeInput();

            elements.messageInput.focus();
        });
    });

    document.addEventListener("keydown", event => {
        if (event.key === "Escape") {
            closeSidebar();
            closeMemoryModal();
            closeCamera();
            closeAllConversationMenus();
        }
    });
}


/* =========================================================
   SYSTEM STATUS
   ========================================================= */

async function checkSystemStatus() {
    try {
        const result = await apiRequest("/status");

        const ai = result.ai || {};

        const online =
            ai.connected === true ||
            ai.available === true ||
            ai.status === "online" ||
            ai.success === true;

        updateModelStatus(
            online,
            online ? "NOVA Online" : "NOVA Offline"
        );

    } catch (error) {
        console.error("System status error:", error);

        updateModelStatus(false, "Backend Offline");
    }
}


function updateModelStatus(online, message) {
    if (elements.modelStatusDot) {
        elements.modelStatusDot.classList.toggle("online", online);
        elements.modelStatusDot.classList.toggle("offline", !online);
    }

    if (elements.modelStatusText) {
        elements.modelStatusText.textContent = message;
    }
}


/* =========================================================
   SIDEBAR
   ========================================================= */

function openSidebar() {
    elements.sidebar?.classList.add("open");
    elements.sidebarOverlay?.classList.add("show");
}


function closeSidebar() {
    elements.sidebar?.classList.remove("open");
    elements.sidebarOverlay?.classList.remove("show");
}


/* =========================================================
   CONVERSATION MANAGEMENT
   ========================================================= */

async function loadConversations() {
    try {
        const result = await apiRequest("/conversations");

        state.conversations = Array.isArray(result.conversations)
            ? result.conversations
            : [];

        renderConversations();

    } catch (error) {
        console.error("Could not load conversations:", error);

        if (elements.conversationList) {
            elements.conversationList.innerHTML = `
                <div class="empty-conversations">
                    Could not load conversations
                </div>
            `;
        }
    }
}


function renderConversations() {
    if (!elements.conversationList) return;

    elements.conversationList.innerHTML = "";

    if (state.conversations.length === 0) {
        elements.conversationList.innerHTML = `
            <div class="empty-conversations">
                No conversations yet
            </div>
        `;
        return;
    }

    state.conversations.forEach(conversation => {
        const id = Number(conversation.id);

        const item = document.createElement("div");

        item.className = "conversation-item";

        if (id === Number(state.activeConversationId)) {
            item.classList.add("active");
        }

        item.dataset.id = String(id);

        const title = document.createElement("span");

        title.className = "conversation-item-title";
        title.textContent = conversation.title || "New Chat";

        const menuButton = document.createElement("button");

        menuButton.className = "conversation-item-menu";
        menuButton.type = "button";
        menuButton.textContent = "•••";
        menuButton.title = "Conversation options";

        menuButton.addEventListener("click", event => {
            event.stopPropagation();
            toggleConversationMenu(id, item);
        });

        item.addEventListener("click", () => {
            openConversation(id);
        });

        item.appendChild(title);
        item.appendChild(menuButton);

        elements.conversationList.appendChild(item);
    });
}


async function createNewChat() {
    stopGeneration();
    stopSpeech();

    clearSelectedAttachments();

    state.messages = [];
    state.activeConversationId = null;

    localStorage.removeItem(STORAGE_KEYS.conversation);

    renderMessages();

    closeSidebar();

    elements.messageInput?.focus();

    try {
        const result = await apiRequest("/conversations", {
            method: "POST",
            body: {
                title: "New Chat"
            }
        });

        const conversation = result.conversation;

        if (conversation?.id) {
            state.activeConversationId = Number(conversation.id);

            saveActiveConversation();

            await loadConversations();

            renderMessages();
        }

    } catch (error) {
        console.error("Could not create conversation:", error);

        showNotification(getErrorMessage(error));
    }
}


async function openConversation(conversationId) {
    stopGeneration();
    stopSpeech();

    clearSelectedAttachments();

    try {
        const result = await apiRequest(
            `/conversations/${conversationId}`
        );

        state.activeConversationId = Number(conversationId);

        state.messages = Array.isArray(result.messages)
            ? result.messages
            : [];

        saveActiveConversation();

        renderMessages();

        renderConversations();

        closeSidebar();

    } catch (error) {
        showNotification(getErrorMessage(error));
    }
}


async function loadSavedConversation() {
    const savedId = localStorage.getItem(STORAGE_KEYS.conversation);

    if (!savedId) {
        state.activeConversationId = null;
        renderMessages();
        return;
    }

    const conversationId = Number(savedId);

    if (!Number.isInteger(conversationId)) {
        localStorage.removeItem(STORAGE_KEYS.conversation);
        renderMessages();
        return;
    }

    const exists = state.conversations.some(
        item => Number(item.id) === conversationId
    );

    if (!exists) {
        localStorage.removeItem(STORAGE_KEYS.conversation);
        state.activeConversationId = null;
        renderMessages();
        return;
    }

    await openConversation(conversationId);
}


function saveActiveConversation() {
    if (state.activeConversationId) {
        localStorage.setItem(
            STORAGE_KEYS.conversation,
            String(state.activeConversationId)
        );
    } else {
        localStorage.removeItem(STORAGE_KEYS.conversation);
    }
}


/* =========================================================
   CONVERSATION MENUS
   ========================================================= */

function closeAllConversationMenus() {
    document.querySelectorAll(".conversation-menu").forEach(menu => {
        menu.remove();
    });

    state.currentMenuConversationId = null;
}


function toggleConversationMenu(conversationId, parent) {
    const existing = parent.querySelector(".conversation-menu");

    closeAllConversationMenus();

    if (existing) return;

    const menu = document.createElement("div");

    menu.className = "conversation-menu";

    const actions = [
        {
            label: "Rename",
            action: () => renameConversation(conversationId)
        },
        {
            label: "Archive",
            action: () => archiveConversation(conversationId)
        },
        {
            label: "Delete",
            action: () => deleteConversation(conversationId)
        }
    ];

    actions.forEach(item => {
        const button = document.createElement("button");

        button.type = "button";
        button.textContent = item.label;

        button.addEventListener("click", event => {
            event.stopPropagation();

            closeAllConversationMenus();

            item.action();
        });

        menu.appendChild(button);
    });

    parent.appendChild(menu);

    state.currentMenuConversationId = conversationId;
}


async function renameConversation(conversationId) {
    const conversation = state.conversations.find(
        item => Number(item.id) === Number(conversationId)
    );

    const currentTitle = conversation?.title || "New Chat";

    const newTitle = window.prompt(
        "Enter a new conversation title:",
        currentTitle
    );

    if (newTitle === null) return;

    const title = newTitle.trim();

    if (!title) {
        showNotification("Title cannot be empty.");
        return;
    }

    try {
        await apiRequest(`/conversations/${conversationId}/rename`, {
            method: "PATCH",
            body: { title }
        });

        await loadConversations();

        showNotification("Conversation renamed.");

    } catch (error) {
        showNotification(getErrorMessage(error));
    }
}


async function archiveConversation(conversationId) {
    const confirmed = window.confirm(
        "Archive this conversation?"
    );

    if (!confirmed) return;

    try {
        await apiRequest(
            `/conversations/${conversationId}/archive`,
            { method: "POST" }
        );

        if (Number(state.activeConversationId) === Number(conversationId)) {
            state.activeConversationId = null;
            state.messages = [];

            saveActiveConversation();

            renderMessages();
        }

        await loadConversations();

        showNotification("Conversation archived.");

    } catch (error) {
        showNotification(getErrorMessage(error));
    }
}


async function deleteConversation(conversationId) {
    const confirmed = window.confirm(
        "Permanently delete this conversation?"
    );

    if (!confirmed) return;

    try {
        await apiRequest(`/conversations/${conversationId}`, {
            method: "DELETE"
        });

        if (Number(state.activeConversationId) === Number(conversationId)) {
            state.activeConversationId = null;
            state.messages = [];

            saveActiveConversation();

            renderMessages();
        }

        await loadConversations();

        showNotification("Conversation deleted.");

    } catch (error) {
        showNotification(getErrorMessage(error));
    }
}


/* =========================================================
   CHAT INPUT
   ========================================================= */

function handleInputKeydown(event) {
    if (
        event.key === "Enter" &&
        !event.shiftKey &&
        !event.isComposing
    ) {
        event.preventDefault();
        sendMessage();
    }
}


function updateCharacterCount() {
    if (!elements.messageInput || !elements.characterCount) return;

    const length = elements.messageInput.value.length;

    elements.characterCount.textContent =
        `${length} / ${MAX_MESSAGE_LENGTH}`;
}


function autoResizeInput() {
    if (!elements.messageInput) return;

    elements.messageInput.style.height = "auto";

    elements.messageInput.style.height =
        `${Math.min(elements.messageInput.scrollHeight, 180)}px`;
}


function handleLanguageChange() {
    const language = elements.responseLanguage.value;

    state.selectedLanguage =
        Object.prototype.hasOwnProperty.call(
            LANGUAGE_CONFIG,
            language
        )
            ? language
            : "auto";

    localStorage.setItem(
        STORAGE_KEYS.language,
        state.selectedLanguage
    );
}


/* =========================================================
   CHAT MESSAGING
   ========================================================= */

async function sendMessage() {
    if (state.isGenerating) return;

    const message = elements.messageInput?.value.trim();

    if (!message && !state.selectedDocument && !state.selectedImage) {
        return;
    }

    if (message.length > MAX_MESSAGE_LENGTH) {
        showNotification("Your message is too long.");
        return;
    }

    if (state.selectedDocument) {
        await uploadDocument(message);
        return;
    }

    if (state.selectedImage) {
        await uploadImage(message);
        return;
    }

    if (!message) return;

    elements.messageInput.value = "";

    updateCharacterCount();
    autoResizeInput();

    await ensureConversation();

    if (!state.activeConversationId) {
        showNotification("Could not create a conversation.");
        return;
    }

    addMessageToState("user", message);

    renderMessages();

    showTypingIndicator(true);

    setGeneratingState(true);

    state.abortController = new AbortController();

    try {
        const result = await apiRequest("/chat", {
            method: "POST",
            body: {
                message,
                conversation_id: state.activeConversationId,
                response_language: state.selectedLanguage
            },
            controller: state.abortController
        });

        if (result.conversation_id) {
            state.activeConversationId = Number(result.conversation_id);
            saveActiveConversation();
        }

        const response =
            result.response ||
            result.assistant_message?.content ||
            "";

        if (!response) {
            throw new Error("NOVA returned an empty response.");
        }

        addMessageToState("assistant", response);

        renderMessages();

        if (state.voiceOutputEnabled) {
            speakText(response);
        }

        await loadConversations();

    } catch (error) {
        if (error.name === "AbortError") {
            showNotification("Generation stopped.");
        } else {
            console.error("Chat error:", error);

            addMessageToState(
                "assistant",
                `**Error:** ${getErrorMessage(error)}`
            );

            renderMessages();
        }

    } finally {
        showTypingIndicator(false);

        setGeneratingState(false);

        state.abortController = null;
    }
}


async function ensureConversation() {
    if (state.activeConversationId) return;

    try {
        const result = await apiRequest("/conversations", {
            method: "POST",
            body: {
                title: "New Chat"
            }
        });

        const conversation = result.conversation;

        if (conversation?.id) {
            state.activeConversationId = Number(conversation.id);

            saveActiveConversation();

            await loadConversations();
        }

    } catch (error) {
        console.error("Conversation creation failed:", error);
    }
}


function addMessageToState(role, content, extra = {}) {
    state.messages.push({
        role,
        content,
        created_at: new Date().toISOString(),
        ...extra
    });
}


function setGeneratingState(generating) {
    state.isGenerating = generating;

    if (elements.sendBtn) {
        elements.sendBtn.disabled = generating;
    }

    if (elements.stopBtn) {
        elements.stopBtn.hidden = !generating;
    }
}


function showTypingIndicator(show) {
    if (!elements.typingIndicator) return;

    elements.typingIndicator.hidden = !show;

    if (show) {
        elements.typingIndicator.scrollIntoView({
            behavior: "smooth",
            block: "end"
        });
    }
}


function stopGeneration() {
    if (state.abortController) {
        state.abortController.abort();
    }

    state.abortController = null;

    setGeneratingState(false);

    showTypingIndicator(false);
}


/* =========================================================
   REGENERATE RESPONSE
   ========================================================= */

async function regenerateResponse() {
    if (!state.activeConversationId || state.isGenerating) return;

    const lastUserMessage = [...state.messages]
        .reverse()
        .find(item => item.role === "user");

    if (!lastUserMessage) {
        showNotification("No user message to regenerate.");
        return;
    }

    const lastAssistantIndex = state.messages
        .map(item => item.role)
        .lastIndexOf("assistant");

    if (lastAssistantIndex !== -1) {
        state.messages.splice(lastAssistantIndex, 1);
    }

    renderMessages();

    showTypingIndicator(true);

    setGeneratingState(true);

    state.abortController = new AbortController();

    try {
        const result = await apiRequest(
            `/conversations/${state.activeConversationId}/regenerate`,
            {
                method: "POST",
                body: {
                    response_language: state.selectedLanguage
                },
                controller: state.abortController
            }
        );

        const response =
            result.response ||
            result.assistant_message?.content ||
            "";

        if (!response) {
            throw new Error("NOVA returned an empty response.");
        }

        addMessageToState("assistant", response);

        renderMessages();

        if (state.voiceOutputEnabled) {
            speakText(response);
        }

    } catch (error) {
        if (error.name !== "AbortError") {
            showNotification(getErrorMessage(error));
        }

    } finally {
        showTypingIndicator(false);
        setGeneratingState(false);
        state.abortController = null;
    }
}


/* =========================================================
   MESSAGE RENDERING
   ========================================================= */

function renderMessages() {
    if (!elements.messagesContainer) return;

    elements.messagesContainer.innerHTML = "";

    const hasMessages = state.messages.length > 0;

    if (elements.welcomeScreen) {
        elements.welcomeScreen.hidden = hasMessages;
    }

    if (!hasMessages) return;

    state.messages.forEach((message, index) => {
        const role = message.role === "user" ? "user" : "assistant";

        const wrapper = document.createElement("article");

        wrapper.className = `message ${role}`;

        const avatar = document.createElement("div");

        avatar.className = "message-avatar";
        avatar.textContent = role === "user" ? "U" : "N";

        const body = document.createElement("div");

        body.className = "message-body";

        const header = document.createElement("div");

        header.className = "message-header";

        const author = document.createElement("span");

        author.className = "message-author";
        author.textContent = role === "user" ? "You" : "NOVA";

        const time = document.createElement("span");

        time.className = "message-time";
        time.textContent = formatMessageTime(message.created_at);

        header.appendChild(author);
        header.appendChild(time);

        const content = document.createElement("div");

        content.className = "message-content";

        renderMessageContent(content, message.content || "");

        body.appendChild(header);
        body.appendChild(content);

        if (role === "assistant") {
            body.appendChild(
                createMessageActions(message.content || "", index)
            );
        }

        wrapper.appendChild(avatar);
        wrapper.appendChild(body);

        elements.messagesContainer.appendChild(wrapper);
    });

    elements.messagesContainer.scrollTop =
        elements.messagesContainer.scrollHeight;
}


function renderMessageContent(container, text) {
    if (typeof marked !== "undefined") {
        const html = marked.parse(text);

        if (typeof DOMPurify !== "undefined") {
            container.innerHTML = DOMPurify.sanitize(html);
        } else {
            container.textContent = text;
        }
    } else {
        container.textContent = text;
    }
}


function formatMessageTime(value) {
    if (!value) return "";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return "";

    return date.toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit"
    });
}


function createMessageActions(content, index) {
    const actions = document.createElement("div");

    actions.className = "message-actions";

    const copyButton = document.createElement("button");

    copyButton.className = "message-action-btn";
    copyButton.type = "button";
    copyButton.textContent = "Copy";

    copyButton.addEventListener("click", async () => {
        try {
            await navigator.clipboard.writeText(content);

            showNotification("Response copied.");

        } catch {
            showNotification("Could not copy response.");
        }
    });

    const speakButton = document.createElement("button");

    speakButton.className = "message-action-btn";
    speakButton.type = "button";
    speakButton.textContent = "Speak";

    speakButton.addEventListener("click", () => {
        speakText(content);
    });

    actions.appendChild(copyButton);
    actions.appendChild(speakButton);

    const lastAssistantIndex = state.messages
        .map(item => item.role)
        .lastIndexOf("assistant");

    if (index === lastAssistantIndex) {
        const regenerateButton = document.createElement("button");

        regenerateButton.className = "message-action-btn";
        regenerateButton.type = "button";
        regenerateButton.textContent = "Regenerate";

        regenerateButton.addEventListener("click", regenerateResponse);

        actions.appendChild(regenerateButton);
    }

    const exportButton = document.createElement("button");

    exportButton.className = "message-action-btn";
    exportButton.type = "button";
    exportButton.textContent = "Export";

    exportButton.addEventListener("click", showExportOptions);

    actions.appendChild(exportButton);

    return actions;
}


/* =========================================================
   EXPORT CONVERSATIONS
   ========================================================= */

function showExportOptions() {
    if (!state.activeConversationId) {
        showNotification("No conversation selected.");
        return;
    }

    const choice = window.prompt(
        "Enter export format: TXT or PDF",
        "TXT"
    );

    if (!choice) return;

    const format = choice.trim().toLowerCase();

    if (format !== "txt" && format !== "pdf") {
        showNotification("Choose TXT or PDF.");
        return;
    }

    exportConversation(format);
}


async function exportConversation(format) {
    if (!state.activeConversationId) return;

    const endpoint =
        `/conversations/${state.activeConversationId}/export/${format}`;

    try {
        const response = await fetch(`${API_BASE}${endpoint}`);

        if (!response.ok) {
            let message = "Could not export conversation.";

            try {
                const result = await response.json();
                message = result.error || message;
            } catch {
                // Keep default message.
            }

            throw new Error(message);
        }

        const blob = await response.blob();

        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");

        link.href = url;

        link.download =
            `nova-conversation-${state.activeConversationId}.${format}`;

        document.body.appendChild(link);

        link.click();

        link.remove();

        URL.revokeObjectURL(url);

        showNotification(`${format.toUpperCase()} export completed.`);

    } catch (error) {
        showNotification(getErrorMessage(error));
    }
}


/* =========================================================
   DOCUMENT UPLOAD AND ANALYSIS
   ========================================================= */

function handleDocumentSelection(event) {
    const file = event.target.files?.[0];

    if (!file) return;

    const allowedExtensions = [
        "pdf",
        "docx",
        "txt",
        "md",
        "csv"
    ];

    const extension = file.name.split(".").pop().toLowerCase();

    if (!allowedExtensions.includes(extension)) {
        showNotification("Unsupported document format.");
        event.target.value = "";
        return;
    }

    if (file.size > 20 * 1024 * 1024) {
        showNotification("Document size cannot exceed 20 MB.");
        event.target.value = "";
        return;
    }

    state.selectedDocument = file;
    state.selectedImage = null;

    if (elements.imageInput) {
        elements.imageInput.value = "";
    }

    renderAttachmentPreview();

    showNotification("Document attached.");
}


async function uploadDocument(question = "") {
    const file = state.selectedDocument;

    if (!file) return;

    await ensureConversation();

    if (!state.activeConversationId) {
        showNotification("Could not create a conversation.");
        return;
    }

    const formData = new FormData();

    formData.append("file", file);
    formData.append(
        "question",
        question || "Analyze this document and explain its important information."
    );
    formData.append(
        "conversation_id",
        String(state.activeConversationId)
    );
    formData.append("response_language", state.selectedLanguage);

    const filename = file.name;

    clearSelectedAttachments();

    if (elements.messageInput) {
        elements.messageInput.value = "";
    }

    updateCharacterCount();
    autoResizeInput();

    addMessageToState(
        "user",
        `[Document uploaded: ${filename}]\n${question || "Please analyze this document."}`
    );

    renderMessages();

    showTypingIndicator(true);

    setGeneratingState(true);

    state.abortController = new AbortController();

    try {
        const result = await apiRequest("/documents/analyze", {
            method: "POST",
            body: formData,
            controller: state.abortController
        });

        const response = result.analysis || result.response;

        if (!response) {
            throw new Error("Document analysis returned no response.");
        }

        addMessageToState("assistant", response);

        renderMessages();

        if (state.voiceOutputEnabled) {
            speakText(response);
        }

        await loadConversations();

        showNotification("Document analyzed successfully.");

    } catch (error) {
        if (error.name !== "AbortError") {
            addMessageToState(
                "assistant",
                `**Document analysis failed:** ${getErrorMessage(error)}`
            );

            renderMessages();
        }

    } finally {
        showTypingIndicator(false);
        setGeneratingState(false);
        state.abortController = null;
    }
}


/* =========================================================
   IMAGE UPLOAD AND ANALYSIS
   ========================================================= */

function handleImageSelection(event) {
    const file = event.target.files?.[0];

    if (!file) return;

    const allowedTypes = [
        "image/jpeg",
        "image/png",
        "image/webp"
    ];

    if (!allowedTypes.includes(file.type)) {
        showNotification("Only JPG, PNG and WEBP images are supported.");
        event.target.value = "";
        return;
    }

    if (file.size > 10 * 1024 * 1024) {
        showNotification("Image size cannot exceed 10 MB.");
        event.target.value = "";
        return;
    }

    state.selectedImage = file;
    state.selectedDocument = null;

    if (elements.documentInput) {
        elements.documentInput.value = "";
    }

    renderAttachmentPreview();

    showNotification("Image attached.");
}


async function uploadImage(question = "") {
    const file = state.selectedImage;

    if (!file) return;

    await ensureConversation();

    if (!state.activeConversationId) {
        showNotification("Could not create a conversation.");
        return;
    }

    const formData = new FormData();

    formData.append("file", file);

    formData.append(
        "question",
        question || "Describe and analyze this image."
    );

    formData.append(
        "conversation_id",
        String(state.activeConversationId)
    );

    formData.append("response_language", state.selectedLanguage);

    const filename = file.name;

    clearSelectedAttachments();

    if (elements.messageInput) {
        elements.messageInput.value = "";
    }

    updateCharacterCount();
    autoResizeInput();

    addMessageToState(
        "user",
        `[Image uploaded: ${filename}]\n${question || "Please analyze this image."}`
    );

    renderMessages();

    showTypingIndicator(true);

    setGeneratingState(true);

    state.abortController = new AbortController();

    try {
        const result = await apiRequest("/images/analyze", {
            method: "POST",
            body: formData,
            controller: state.abortController
        });

        const response = result.analysis || result.response;

        if (!response) {
            throw new Error("Image analysis returned no response.");
        }

        addMessageToState("assistant", response);

        renderMessages();

        if (state.voiceOutputEnabled) {
            speakText(response);
        }

        await loadConversations();

        showNotification("Image analyzed successfully.");

    } catch (error) {
        if (error.name !== "AbortError") {
            addMessageToState(
                "assistant",
                `**Image analysis failed:** ${getErrorMessage(error)}`
            );

            renderMessages();
        }

    } finally {
        showTypingIndicator(false);
        setGeneratingState(false);
        state.abortController = null;
    }
}


/* =========================================================
   ATTACHMENT MANAGEMENT
   ========================================================= */

function renderAttachmentPreview() {
    if (!elements.attachmentPreview) return;

    elements.attachmentPreview.innerHTML = "";

    const file =
        state.selectedDocument ||
        state.selectedImage;

    if (!file) return;

    const item = document.createElement("div");

    item.className = "attachment-item";

    const icon = document.createElement("span");

    icon.textContent = state.selectedDocument ? "▤" : "▧";

    const name = document.createElement("span");

    name.className = "attachment-item-name";
    name.textContent = file.name;

    const remove = document.createElement("button");

    remove.className = "attachment-remove";
    remove.type = "button";
    remove.textContent = "×";
    remove.setAttribute("aria-label", "Remove attachment");

    remove.addEventListener("click", clearSelectedAttachments);

    item.appendChild(icon);
    item.appendChild(name);
    item.appendChild(remove);

    elements.attachmentPreview.appendChild(item);
}


function clearSelectedAttachments() {
    state.selectedDocument = null;
    state.selectedImage = null;

    if (elements.documentInput) {
        elements.documentInput.value = "";
    }

    if (elements.imageInput) {
        elements.imageInput.value = "";
    }

    renderAttachmentPreview();
}


/* =========================================================
   CAMERA
   ========================================================= */

async function openCamera() {
    if (!navigator.mediaDevices?.getUserMedia) {
        showNotification("Camera is not supported in this browser.");
        return;
    }

    if (elements.cameraModal) {
        elements.cameraModal.hidden = false;
    }

    await startCamera();
}


async function startCamera() {
    stopCameraStream();

    try {
        state.cameraStream = await navigator.mediaDevices.getUserMedia({
            video: {
                facingMode: state.cameraFacingMode
            },
            audio: false
        });

        if (elements.cameraVideo) {
            elements.cameraVideo.srcObject = state.cameraStream;
            elements.cameraVideo.hidden = false;
        }

        if (elements.cameraPlaceholder) {
            elements.cameraPlaceholder.hidden = true;
        }

        if (elements.capturePhotoBtn) {
            elements.capturePhotoBtn.disabled = false;
        }

    } catch (error) {
        console.error("Camera error:", error);

        if (elements.cameraVideo) {
            elements.cameraVideo.hidden = true;
        }

        if (elements.cameraPlaceholder) {
            elements.cameraPlaceholder.hidden = false;
        }

        showNotification(
            "Could not access camera. Check browser permissions."
        );
    }
}


function stopCameraStream() {
    if (state.cameraStream) {
        state.cameraStream.getTracks().forEach(track => {
            track.stop();
        });

        state.cameraStream = null;
    }

    if (elements.cameraVideo) {
        elements.cameraVideo.srcObject = null;
    }
}


function closeCamera() {
    stopCameraStream();

    if (elements.cameraModal) {
        elements.cameraModal.hidden = true;
    }
}


async function switchCamera() {
    state.cameraFacingMode =
        state.cameraFacingMode === "environment"
            ? "user"
            : "environment";

    await startCamera();
}


function capturePhoto() {
    if (!state.cameraStream || !elements.cameraVideo) {
        showNotification("Camera is not active.");
        return;
    }

    const video = elements.cameraVideo;
    const canvas = elements.cameraCanvas;

    const width = video.videoWidth;
    const height = video.videoHeight;

    if (!width || !height) {
        showNotification("Camera image is not ready.");
        return;
    }

    canvas.width = width;
    canvas.height = height;

    const context = canvas.getContext("2d");

    if (!context) {
        showNotification("Could not capture image.");
        return;
    }

    context.drawImage(video, 0, 0, width, height);

    canvas.toBlob(blob => {
        if (!blob) {
            showNotification("Could not capture image.");
            return;
        }

        const file = new File(
            [blob],
            `nova-camera-${Date.now()}.jpg`,
            {
                type: "image/jpeg"
            }
        );

        state.selectedImage = file;
        state.selectedDocument = null;

        renderAttachmentPreview();

        closeCamera();

        showNotification("Photo captured. Add a question and send it.");

        elements.messageInput?.focus();

    }, "image/jpeg", 0.92);
}


/* =========================================================
   SMART MEMORY
   ========================================================= */

async function openMemoryModal() {
    if (elements.memoryModal) {
        elements.memoryModal.hidden = false;
    }

    closeSidebar();

    await loadMemories();
}


function closeMemoryModal() {
    if (elements.memoryModal) {
        elements.memoryModal.hidden = true;
    }
}


async function loadMemories() {
    if (!elements.memoryList) return;

    elements.memoryList.innerHTML = `
        <div class="memory-empty">Loading memories...</div>
    `;

    try {
        const result = await apiRequest("/memories");

        state.memories = Array.isArray(result.memories)
            ? result.memories
            : [];

        renderMemories(state.memories);

    } catch (error) {
        elements.memoryList.innerHTML = `
            <div class="memory-empty">
                ${escapeHTML(getErrorMessage(error))}
            </div>
        `;
    }
}


function renderMemories(memories) {
    if (!elements.memoryList) return;

    elements.memoryList.innerHTML = "";

    if (elements.memoryCount) {
        elements.memoryCount.textContent =
            `${memories.length} ${memories.length === 1 ? "memory" : "memories"}`;
    }

    if (memories.length === 0) {
        elements.memoryList.innerHTML = `
            <div class="memory-empty">
                No memories found.
            </div>
        `;
        return;
    }

    memories.forEach(item => {
        const card = document.createElement("article");

        card.className = "memory-item";

        const content = document.createElement("div");

        content.className = "memory-item-content";
        content.textContent = item.content || "";

        const meta = document.createElement("div");

        meta.className = "memory-item-meta";

        const category = document.createElement("span");

        category.className = "memory-category";
        category.textContent = item.category || "general";

        const actions = document.createElement("div");

        actions.className = "memory-item-actions";

        const editButton = document.createElement("button");

        editButton.type = "button";
        editButton.textContent = "Edit";

        editButton.addEventListener("click", () => {
            editMemory(item);
        });

        const deleteButton = document.createElement("button");

        deleteButton.type = "button";
        deleteButton.textContent = "Delete";

        deleteButton.addEventListener("click", () => {
            requestMemoryDeletion([item.id]);
        });

        actions.appendChild(editButton);
        actions.appendChild(deleteButton);

        meta.appendChild(category);
        meta.appendChild(actions);

        card.appendChild(content);
        card.appendChild(meta);

        elements.memoryList.appendChild(card);
    });
}


function handleMemorySearch() {
    const query = elements.memorySearch?.value.trim().toLowerCase() || "";

    if (!query) {
        renderMemories(state.memories);
        return;
    }

    const filtered = state.memories.filter(item => {
        const content = String(item.content || "").toLowerCase();
        const category = String(item.category || "").toLowerCase();

        return content.includes(query) || category.includes(query);
    });

    renderMemories(filtered);
}


async function editMemory(item) {
    const content = window.prompt(
        "Edit memory:",
        item.content || ""
    );

    if (content === null) return;

    const updatedContent = content.trim();

    if (!updatedContent) {
        showNotification("Memory content cannot be empty.");
        return;
    }

    const category = window.prompt(
        "Enter category: education, skills, preferences, personal, general",
        item.category || "general"
    );

    if (category === null) return;

    try {
        await apiRequest(`/memories/${item.id}`, {
            method: "PATCH",
            body: {
                content: updatedContent,
                category: category.trim().toLowerCase()
            }
        });

        await loadMemories();

        showNotification("Memory updated.");

    } catch (error) {
        showNotification(getErrorMessage(error));
    }
}


async function requestMemoryDeletion(memoryIds) {
    if (!Array.isArray(memoryIds) || memoryIds.length === 0) {
        return;
    }

    const confirmed = window.confirm(
        `Request deletion of ${memoryIds.length} selected memory item(s)?`
    );

    if (!confirmed) return;

    try {
        const result = await apiRequest("/memories/delete-request", {
            method: "POST",
            body: {
                memory_ids: memoryIds
            }
        });

        const actionId =
            result.action_id ??
            result.action?.id ??
            (typeof result.action === "number" ? result.action : null);

        if (!actionId) {
            throw new Error(
                "The server did not return a deletion confirmation ID."
            );
        }

        state.memoryActionId = Number(actionId);

        const finalConfirmation = window.confirm(
            "Confirm permanent deletion of the selected memories?"
        );

        await apiRequest("/memories/confirm-delete", {
            method: "POST",
            body: {
                action_id: state.memoryActionId,
                confirmed: finalConfirmation
            }
        });

        state.memoryActionId = null;

        await loadMemories();

        showNotification(
            finalConfirmation
                ? "Memory deletion processed."
                : "Memory deletion cancelled."
        );

    } catch (error) {
        state.memoryActionId = null;

        showNotification(getErrorMessage(error));
    }
}


/* =========================================================
   VOICE INPUT
   ========================================================= */

function initializeVoiceRecognition() {
    const Recognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    if (!Recognition) {
        if (elements.micBtn) {
            elements.micBtn.disabled = true;
            elements.micBtn.title = "Voice recognition is not supported";
        }

        return;
    }

    state.speechRecognition = new Recognition();

    state.speechRecognition.continuous = false;
    state.speechRecognition.interimResults = true;
    state.speechRecognition.maxAlternatives = 1;

    state.speechRecognition.onstart = () => {
        state.isListening = true;

        elements.micBtn?.classList.add("active");

        showNotification("Listening...");
    };

    state.speechRecognition.onresult = event => {
        let transcript = "";

        for (
            let index = event.resultIndex;
            index < event.results.length;
            index++
        ) {
            transcript += event.results[index][0].transcript;
        }

        if (elements.messageInput) {
            elements.messageInput.value = transcript;

            updateCharacterCount();
            autoResizeInput();
        }
    };

    state.speechRecognition.onerror = event => {
        console.error("Speech recognition error:", event.error);

        if (event.error !== "no-speech") {
            showNotification(`Voice input error: ${event.error}`);
        }
    };

    state.speechRecognition.onend = () => {
        state.isListening = false;

        elements.micBtn?.classList.remove("active");
    };
}


function toggleVoiceInput() {
    if (!state.speechRecognition) {
        showNotification("Voice input is not supported in this browser.");
        return;
    }

    if (state.isListening) {
        state.speechRecognition.stop();
        return;
    }

    const language = state.selectedLanguage;

    state.speechRecognition.lang =
        LANGUAGE_CONFIG[language]?.locale || "en-IN";

    try {
        state.speechRecognition.start();
    } catch (error) {
        console.error("Could not start voice input:", error);

        showNotification("Could not start voice input.");
    }
}


/* =========================================================
   VOICE OUTPUT
   ========================================================= */

let speechPlaybackToken = 0;
let speechPauseTimer = null;
let activeSpeechUtterance = null;

const SPEECH_PAUSES = Object.freeze({
    comma: 190,
    clause: 280,
    sentence: 430,
    paragraph: 620,
    continuation: 90
});

const SPEECH_RATES = Object.freeze({
    en: 0.96,
    te: 0.93,
    hi: 0.94,
    ta: 0.93,
    kn: 0.93,
    ml: 0.92
});


function prepareSpeechText(text) {
    let spoken = String(text || "");

    // Omit code blocks instead of reading programming syntax aloud.
    spoken = spoken.replace(/```[\s\S]*?```/g, " Code block omitted. ");

    // Keep inline code and link labels, but remove formatting and URLs.
    spoken = spoken.replace(/`([^`]+)`/g, "$1");
    spoken = spoken.replace(/!\[([^\]]*)\]\([^)]+\)/g, "$1");
    spoken = spoken.replace(/\[([^\]]+)\]\((?:https?:\/\/)?[^)]+\)/g, "$1");
    spoken = spoken.replace(/https?:\/\/\S+/g, " link ");

    // Remove Markdown headings, list markers and emphasis.
    spoken = spoken.replace(/^\s{0,3}#{1,6}\s*/gm, "");
    spoken = spoken.replace(/^\s*[-*+]\s+/gm, "");
    spoken = spoken.replace(/^\s*\d+[.)]\s+/gm, "");
    spoken = spoken.replace(/\*\*(.*?)\*\*/gs, "$1");
    spoken = spoken.replace(/__(.*?)__/gs, "$1");
    spoken = spoken.replace(/\*(.*?)\*/gs, "$1");
    spoken = spoken.replace(/_(.*?)_/gs, "$1");
    spoken = spoken.replace(/[>`~]/g, " ");

    // Emoji are visual decoration and usually do not need to be spoken.
    try {
        spoken = spoken.replace(
            /[\p{Extended_Pictographic}\p{Regional_Indicator}\uFE0F\u200D]/gu,
            " "
        );
    } catch {
        spoken = spoken.replace(
            /[\u{1F300}-\u{1FAFF}\u{1F1E6}-\u{1F1FF}\u{2600}-\u{27BF}]/gu,
            " "
        );
    }

    spoken = spoken.replace(/\r\n?/g, "\n");
    spoken = spoken.replace(/[ \t]+([,;:!?।॥])/g, "$1");
    spoken = spoken.replace(/,([\p{L}])/gu, ", $1");
    spoken = spoken.replace(/([!?।॥])([\p{L}])/gu, "$1 $2");
    spoken = spoken.replace(/[ \t]{2,}/g, " ");
    spoken = spoken.replace(/[ \t]*\n[ \t]*/g, "\n");
    spoken = spoken.replace(/\n{3,}/g, "\n\n");

    return spoken.trim().slice(0, 12000);
}


function detectSpeechLanguage(text) {
    const ranges = {
        hi: [0x0900, 0x097F],
        ta: [0x0B80, 0x0BFF],
        te: [0x0C00, 0x0C7F],
        kn: [0x0C80, 0x0CFF],
        ml: [0x0D00, 0x0D7F]
    };

    const counts = {};

    for (const character of String(text || "")) {
        if (!/\p{L}/u.test(character)) continue;

        const code = character.codePointAt(0);

        for (const [language, [start, end]] of Object.entries(ranges)) {
            if (code >= start && code <= end) {
                counts[language] = (counts[language] || 0) + 1;
                break;
            }
        }
    }

    const detected = Object.entries(counts)
        .sort((a, b) => b[1] - a[1])[0];

    return detected ? detected[0] : "en";
}


function resolveSpeechLanguage(text) {
    const selected = state.selectedLanguage;

    if (
        selected &&
        selected !== "auto" &&
        Object.prototype.hasOwnProperty.call(LANGUAGE_CONFIG, selected)
    ) {
        return selected;
    }

    // In Auto mode, select the voice from the script NOVA actually used.
    return detectSpeechLanguage(text);
}


function normalizeSpeechLocale(locale) {
    return String(locale || "")
        .replace(/_/g, "-")
        .toLowerCase();
}


function waitForSpeechVoices(timeout = 1400) {
    const synthesis = window.speechSynthesis;
    const existing = synthesis.getVoices() || [];

    if (existing.length) {
        return Promise.resolve(existing);
    }

    return new Promise(resolve => {
        let finished = false;

        const finish = () => {
            if (finished) return;
            finished = true;

            clearTimeout(timer);
            synthesis.removeEventListener("voiceschanged", onVoicesChanged);
            resolve(synthesis.getVoices() || []);
        };

        const onVoicesChanged = () => {
            if ((synthesis.getVoices() || []).length) {
                finish();
            }
        };

        const timer = setTimeout(finish, timeout);
        synthesis.addEventListener("voiceschanged", onVoicesChanged);
    });
}


function selectSpeechVoice(voices, language) {
    const languageConfig = LANGUAGE_CONFIG[language];
    if (!languageConfig || !Array.isArray(voices) || !voices.length) {
        return null;
    }

    const targetLocale = normalizeSpeechLocale(languageConfig.locale);
    const baseLanguage = targetLocale.split("-")[0];

    const matching = voices.filter(voice => {
        const locale = normalizeSpeechLocale(voice.lang);
        return locale === baseLanguage || locale.startsWith(baseLanguage + "-");
    });

    if (!matching.length) return null;

    matching.sort((first, second) => {
        const score = voice => {
            const locale = normalizeSpeechLocale(voice.lang);
            let points = 0;

            if (locale === targetLocale) points += 100;
            else if (locale.startsWith(baseLanguage + "-")) points += 60;
            else if (locale === baseLanguage) points += 40;

            // Prefer voices provided locally by macOS when locale quality is equal.
            if (voice.localService) points += 8;
            if (voice.default) points += 3;

            return points;
        };

        return score(second) - score(first);
    });

    return matching[0];
}


function isSpeechDigit(character) {
    return Boolean(character && /\d/.test(character));
}


function isSpeechClosingCharacter(character) {
    return Boolean(character && /["'’”»\)\]\}]/u.test(character));
}


function shouldSplitSpeechAtPeriod(text, index, current) {
    const previous = text[index - 1] || "";
    const next = text[index + 1] || "";

    // Keep decimal values and numeric formats together (for example 3.14).
    if (isSpeechDigit(previous) && isSpeechDigit(next)) return false;

    // Avoid pauses inside common abbreviations.
    const tokenMatch = current.trim().match(/(?:^|\s)([a-z.]+)$/i);
    if (tokenMatch) {
        const token = tokenMatch[1].toLowerCase();
        const abbreviations = new Set([
            "mr", "mrs", "ms", "dr", "prof", "sr", "jr", "st",
            "vs", "etc", "e.g", "i.e", "no", "fig", "approx"
        ]);

        if (abbreviations.has(token)) return false;

        // Keep single-letter initials with the following name.
        if (token.length === 1 && /\s/.test(next) && /[A-Z]/.test(text[index + 2] || "")) {
            return false;
        }
    }

    // A full stop is a boundary when followed by whitespace or the end.
    return !next || /\s/.test(next) || isSpeechClosingCharacter(next);
}


function splitSpeechIntoSegments(text, maxLength = 320) {
    const segments = [];
    let current = "";

    function appendSegment(value, pauseAfter) {
        let remaining = value.trim();
        if (!remaining) return;

        // Long passages are divided only at word boundaries, never mid-word.
        while (remaining.length > maxLength) {
            let splitAt = remaining.lastIndexOf(" ", maxLength);

            if (splitAt < Math.floor(maxLength * 0.55)) {
                splitAt = remaining.indexOf(" ", maxLength);
            }

            if (splitAt <= 0) break;

            segments.push({
                text: remaining.slice(0, splitAt).trim(),
                pauseAfter: SPEECH_PAUSES.continuation
            });

            remaining = remaining.slice(splitAt).trim();
        }

        if (remaining) {
            segments.push({ text: remaining, pauseAfter });
        }
    }

    function flush(pauseAfter) {
        appendSegment(current, pauseAfter);
        current = "";
    }

    for (let index = 0; index < text.length; index++) {
        const character = text[index];

        if (character === "\n") {
            const paragraphBreak = text[index + 1] === "\n";
            flush(paragraphBreak ? SPEECH_PAUSES.paragraph : SPEECH_PAUSES.sentence);

            while (text[index + 1] === "\n" || text[index + 1] === " " || text[index + 1] === "\t") {
                index++;
            }
            continue;
        }

        if (character === "," || character === "，") {
            // Do not split thousands separators such as 1,000.
            if (isSpeechDigit(text[index - 1]) && isSpeechDigit(text[index + 1])) {
                current += character;
                continue;
            }

            current += character;
            flush(SPEECH_PAUSES.comma);

            while (text[index + 1] === " " || text[index + 1] === "\t") index++;
            continue;
        }

        if (character === ";" || character === "；" || character === ":" || character === "：") {
            // Keep time expressions such as 10:30 together.
            if (
                (character === ":" || character === "：") &&
                isSpeechDigit(text[index - 1]) &&
                isSpeechDigit(text[index + 1])
            ) {
                current += character;
                continue;
            }

            current += character;
            flush(SPEECH_PAUSES.clause);

            while (text[index + 1] === " " || text[index + 1] === "\t") index++;
            continue;
        }

        if (character === "." && !shouldSplitSpeechAtPeriod(text, index, current)) {
            current += character;
            continue;
        }

        if ([".", "!", "?", "。", "！", "？", "…", "।", "॥"].includes(character)) {
            current += character;

            // Preserve punctuation groups such as ...?! and their closing quotes.
            while ([".", "!", "?", "。", "！", "？", "…", "।", "॥"].includes(text[index + 1])) {
                current += text[++index];
            }

            while (isSpeechClosingCharacter(text[index + 1])) {
                current += text[++index];
            }

            let lookahead = index + 1;
            while (text[lookahead] === " " || text[lookahead] === "\t") {
                lookahead++;
            }

            const paragraphBreak =
                text[lookahead] === "\n" && text[lookahead + 1] === "\n";

            const pause = (
                /[…]{1,}|\.{2,}/u.test(current.slice(-8)) || paragraphBreak
            )
                ? SPEECH_PAUSES.paragraph
                : SPEECH_PAUSES.sentence;

            flush(pause);

            while (text[index + 1] === " " || text[index + 1] === "\t") index++;
            continue;
        }

        current += character;
    }

    flush(0);
    return segments;
}


async function speakText(text) {
    if (!("speechSynthesis" in window) || typeof SpeechSynthesisUtterance === "undefined") {
        showNotification("Speech output is not supported.");
        return;
    }

    const cleanedText = prepareSpeechText(text);
    if (!cleanedText) {
        showNotification("There is no readable text to speak.");
        return;
    }

    stopSpeech();
    const playbackToken = speechPlaybackToken;
    const language = resolveSpeechLanguage(cleanedText);
    const languageConfig = LANGUAGE_CONFIG[language] || LANGUAGE_CONFIG.en;

    const voices = await waitForSpeechVoices();

    // A newer Speak request or Stop action may have occurred while voices loaded.
    if (playbackToken !== speechPlaybackToken) return;

    const voice = selectSpeechVoice(voices, language);
    const segments = splitSpeechIntoSegments(cleanedText);

    if (!segments.length) return;

    const rate = SPEECH_RATES[language] || 0.94;
    let segmentIndex = 0;

    function speakNextSegment() {
        if (playbackToken !== speechPlaybackToken) return;

        if (segmentIndex >= segments.length) {
            activeSpeechUtterance = null;
            return;
        }

        const segment = segments[segmentIndex++];
        const utterance = new SpeechSynthesisUtterance(segment.text);

        activeSpeechUtterance = utterance;
        utterance.lang = voice?.lang || languageConfig.locale;
        utterance.rate = rate;
        utterance.pitch = 1;
        utterance.volume = 1;

        if (voice) {
            utterance.voice = voice;
        }

        utterance.onend = () => {
            if (playbackToken !== speechPlaybackToken) return;

            activeSpeechUtterance = null;

            if (segmentIndex >= segments.length) return;

            // Explicit pauses make commas, clauses and sentence endings audible
            // even on speech engines that barely pause for punctuation.
            speechPauseTimer = setTimeout(() => {
                speechPauseTimer = null;
                speakNextSegment();
            }, segment.pauseAfter);
        };

        utterance.onerror = event => {
            if (playbackToken !== speechPlaybackToken) return;

            if (event.error === "canceled" || event.error === "interrupted") {
                return;
            }

            console.error("Speech output error:", event.error);
            activeSpeechUtterance = null;
            showNotification(`Speech playback error: ${event.error}`);
        };

        try {
            window.speechSynthesis.speak(utterance);
            window.speechSynthesis.resume();
        } catch (error) {
            console.error("Could not start speech:", error);
            activeSpeechUtterance = null;
            showNotification("Could not start speech output.");
        }
    }

    speakNextSegment();
}


function stopSpeech() {
    // Invalidate pending voice-load callbacks, utterance events and pause timers.
    speechPlaybackToken++;

    if (speechPauseTimer !== null) {
        clearTimeout(speechPauseTimer);
        speechPauseTimer = null;
    }

    activeSpeechUtterance = null;

    if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
    }
}


function toggleSpeechOutput() {
    state.voiceOutputEnabled = !state.voiceOutputEnabled;

    localStorage.setItem(
        STORAGE_KEYS.voiceOutput,
        String(state.voiceOutputEnabled)
    );

    showNotification(
        state.voiceOutputEnabled
            ? "Automatic voice output enabled."
            : "Automatic voice output disabled."
    );

    if (!state.voiceOutputEnabled) {
        stopSpeech();
    }
}


/* =========================================================
   HTML ESCAPING
   ========================================================= */

function escapeHTML(value) {
    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}


/* =========================================================
   PAGE VISIBILITY
   ========================================================= */

document.addEventListener("visibilitychange", () => {
    if (document.hidden && state.isListening) {
        state.speechRecognition?.stop();
    }
});


/* =========================================================
   CLEANUP
   ========================================================= */

window.addEventListener("beforeunload", () => {
    stopCameraStream();
    stopSpeech();

    if (state.abortController) {
        state.abortController.abort();
    }
});


/* =========================================================
   GLOBAL NOVA CONTROLS
   ========================================================= */

window.NOVA = {
    newChat: createNewChat,
    sendMessage,
    stopGeneration,
    regenerateResponse,

    loadConversations,
    openConversation,

    openMemoryManager: openMemoryModal,
    loadMemories,

    exportConversation,

    toggleVoiceInput,
    toggleSpeechOutput,
    speakText,
    stopSpeech,

    openCamera,
    closeCamera
};
