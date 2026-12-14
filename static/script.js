// ========================================
// 1. GET HTML ELEMENTS
// ========================================

const chatForm = document.getElementById("chat-form");
const userInput = document.getElementById("user-input");
const chatMessages = document.getElementById("chat-messages");

const clearChat = document.getElementById("clear-chat");
const newChat = document.getElementById("new-chat");
const chatHistory = document.getElementById("chat-history");
const historySearch = document.getElementById("history-search");
const clearAllChats = document.getElementById("clear-all-chats");
const sendButton = document.getElementById("send-button");

const profileButton = document.getElementById("profile-button");
const profileMenu = document.getElementById("profile-menu");
const settingsButton = document.getElementById("settings-button");
const sidebarToggle = document.getElementById("sidebar-toggle");
const sidebar = document.getElementById("sidebar");

const imagesButton = document.getElementById("images-button");
const libraryButton = document.getElementById("library-button");
const pluginsButton = document.getElementById("plugins-button");
const moreButton = document.getElementById("more-button");

// ========================================
// 2. CONVERSATION VARIABLES
// ========================================

let conversations = [];
let activeConversationId = null;

// ========================================
// 3. GET CURRENT TIME
// ========================================

function getCurrentTime() {
  return new Date().toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
}

// ========================================
// 4. API REQUEST FUNCTION
// ========================================

async function apiRequest(url, method = "GET", body = null) {
  const options = {
    method: method,
    headers: {
      "Content-Type": "application/json",
    },
  };

  if (body !== null) {
    options.body = JSON.stringify(body);
  }

  const response = await fetch(url, options);

  if (!response.ok) {
    if (response.status === 401) {
      window.location.href = "/login";
      throw new Error("Please login again.");
    }

    const errorData = await response.json().catch(() => ({}));

    throw new Error(
      errorData.error || errorData.message || "Something went wrong.",
    );
  }

  return await response.json();
}

// ========================================
// 5. GET ACTIVE CONVERSATION
// ========================================

function getActiveConversation() {
  return conversations.find((chat) => chat.id === activeConversationId);
}

// ========================================
// 6. SAVE CONVERSATION TO DATABASE
// ========================================

async function saveConversation(chat) {
  try {
    const chatData = {
      title: chat.title,
      messages: chat.messages,
    };

    if (chat.id === null) {
      const data = await apiRequest("/conversations", "POST", chatData);

      chat.id = data.id;
    } else {
      await apiRequest(`/conversations/${chat.id}`, "PUT", chatData);
    }

    return true;
  } catch (error) {
    console.error("Save Conversation Error:", error);
    alert("Unable to save chat. Please try again.");
    return false;
  }
}

// ========================================
// 7. CREATE NEW CONVERSATION
// ========================================

async function createNewChat() {
  const newConversation = {
    id: null,
    title: "New Chat",
    messages: [
      {
        role: "bot",
        text: "Hello! How can I help you?",
        time: getCurrentTime(),
      },
    ],
  };

  const saved = await saveConversation(newConversation);

  if (!saved) {
    return;
  }

  conversations.unshift(newConversation);
  activeConversationId = newConversation.id;

  renderAll();

  userInput.value = "";
  userInput.focus();
}

// ========================================
// 8. DISPLAY MESSAGE
// ========================================

function displayMessage(role, text, time) {
  const messageElement = document.createElement("div");

  messageElement.classList.add(
    role === "user" ? "user-message" : "bot-message",
  );

  const messageText = document.createElement("div");
  messageText.classList.add("message-text");
  messageText.textContent = text;

  const messageTime = document.createElement("small");
  messageTime.classList.add("message-time");
  messageTime.textContent = time || "";

  messageElement.appendChild(messageText);
  messageElement.appendChild(messageTime);

  chatMessages.appendChild(messageElement);
}

// ========================================
// 9. RENDER ACTIVE CHAT
// ========================================

function renderActiveChat() {
  chatMessages.innerHTML = "";

  const activeChat = getActiveConversation();

  if (!activeChat) {
    return;
  }

  activeChat.messages.forEach((message) => {
    displayMessage(message.role, message.text, message.time);
  });

  chatMessages.scrollTop = chatMessages.scrollHeight;
}

// ========================================
// 10. RENDER CHAT HISTORY
// ========================================

function renderChatHistory() {
  chatHistory.innerHTML = "";

  const searchText = historySearch.value.trim().toLowerCase();

  const filteredChats = conversations.filter((chat) => {
    const titleMatches = chat.title.toLowerCase().includes(searchText);

    const messageMatches = chat.messages.some((message) =>
      message.text.toLowerCase().includes(searchText),
    );

    return titleMatches || messageMatches;
  });

  if (filteredChats.length === 0) {
    const noHistory = document.createElement("p");
    noHistory.classList.add("no-history");
    noHistory.textContent = "No conversations found.";

    chatHistory.appendChild(noHistory);
    return;
  }

  filteredChats.forEach((chat) => {
    const historyItem = document.createElement("div");
    historyItem.classList.add("history-item");

    if (chat.id === activeConversationId) {
      historyItem.classList.add("active");
    }

    const selectButton = document.createElement("button");
    selectButton.classList.add("history-select");
    selectButton.textContent = "💬 " + chat.title;
    selectButton.title = chat.title;

    selectButton.addEventListener("click", function () {
      activeConversationId = chat.id;
      renderAll();
    });

    const deleteButton = document.createElement("button");
    deleteButton.classList.add("history-delete");
    deleteButton.textContent = "×";
    deleteButton.title = "Delete this conversation";

    deleteButton.addEventListener("click", function () {
      deleteConversation(chat.id);
    });

    historyItem.appendChild(selectButton);
    historyItem.appendChild(deleteButton);

    chatHistory.appendChild(historyItem);
  });
}

// ========================================
// 11. RENDER EVERYTHING
// ========================================

function renderAll() {
  renderActiveChat();
  renderChatHistory();
}

// ========================================
// 12. ADD MESSAGE TO CONVERSATION
// ========================================

async function addMessage(role, text) {
  const activeChat = getActiveConversation();

  if (!activeChat) {
    return false;
  }

  const message = {
    role: role,
    text: text,
    time: getCurrentTime(),
  };

  activeChat.messages.push(message);

  if (role === "user" && activeChat.title === "New Chat") {
    activeChat.title = text.slice(0, 30);

    if (text.length > 30) {
      activeChat.title += "...";
    }
  }

  renderAll();

  return await saveConversation(activeChat);
}

// ========================================
// 13. BOT TYPING ANIMATION
// ========================================

async function typeBotMessage(text, conversationId) {
  const messageElement = document.createElement("div");
  messageElement.classList.add("bot-message");

  const messageText = document.createElement("div");
  messageText.classList.add("message-text");

  const messageTime = document.createElement("small");
  messageTime.classList.add("message-time");

  messageElement.appendChild(messageText);
  messageElement.appendChild(messageTime);

  chatMessages.appendChild(messageElement);

  for (let i = 0; i < text.length; i++) {
    if (activeConversationId !== conversationId) {
      messageElement.remove();
      return;
    }

    messageText.textContent += text[i];
    chatMessages.scrollTop = chatMessages.scrollHeight;

    await new Promise((resolve) => setTimeout(resolve, 15));
  }

  messageTime.textContent = getCurrentTime();
}

// ========================================
// 14. LOAD CONVERSATIONS FROM DATABASE
// ========================================

async function loadConversations() {
  try {
    const data = await apiRequest("/conversations");

    conversations = data.conversations.map((chat) => ({
      id: chat.id,
      title: chat.title,
      messages: Array.isArray(chat.messages) ? chat.messages : [],
    }));

    if (conversations.length > 0) {
      activeConversationId = conversations[0].id;
      renderAll();
    } else {
      await createNewChat();
    }
  } catch (error) {
    console.error("Loading History Error:", error);
    alert("Unable to load chat history.");
  }
}

// ========================================
// 15. DELETE ONE CONVERSATION
// ========================================

async function deleteConversation(chatId) {
  const confirmDelete = confirm(
    "Are you sure you want to delete this conversation?",
  );

  if (!confirmDelete) {
    return;
  }

  try {
    await apiRequest(`/conversations/${chatId}`, "DELETE");

    conversations = conversations.filter((chat) => chat.id !== chatId);

    if (activeConversationId === chatId) {
      activeConversationId = null;
    }

    if (conversations.length > 0) {
      if (!getActiveConversation()) {
        activeConversationId = conversations[0].id;
      }

      renderAll();
    } else {
      await createNewChat();
    }
  } catch (error) {
    console.error("Delete Chat Error:", error);
    alert("Unable to delete conversation.");
  }
}

// ========================================
// 16. DELETE ALL CONVERSATIONS
// ========================================

async function deleteAllConversations() {
  const confirmDelete = confirm(
    "Are you sure you want to delete ALL chat history? This action cannot be undone.",
  );

  if (!confirmDelete) {
    return;
  }

  try {
    await apiRequest("/conversations/clear", "POST", {});

    conversations = [];
    activeConversationId = null;
    historySearch.value = "";

    await createNewChat();

    alert("All chat history deleted successfully!");
  } catch (error) {
    console.error("Clear All Chats Error:", error);
    alert("Unable to clear chat history.");
  }
}

// ========================================
// 17. NEW CHAT BUTTON
// ========================================

newChat.addEventListener("click", function () {
  createNewChat();
});

// ========================================
// 18. CLEAR CURRENT CHAT
// ========================================

clearChat.addEventListener("click", async function () {
  const confirmClear = confirm(
    "Are you sure you want to clear this conversation?",
  );

  if (!confirmClear) {
    return;
  }

  const activeChat = getActiveConversation();

  if (!activeChat) {
    return;
  }

  activeChat.title = "New Chat";

  activeChat.messages = [
    {
      role: "bot",
      text: "Hello! How can I help you?",
      time: getCurrentTime(),
    },
  ];

  const saved = await saveConversation(activeChat);

  if (saved) {
    renderAll();
    userInput.value = "";
  }
});

// ========================================
// 19. CLEAR ALL CHATS BUTTON
// ========================================

clearAllChats.addEventListener("click", function () {
  deleteAllConversations();
});

// ========================================
// 20. SEND MESSAGE TO FLASK BACKEND
// ========================================

chatForm.addEventListener("submit", async function (event) {
  event.preventDefault();

  const message = userInput.value.trim();

  if (message === "") {
    return;
  }

  const activeChat = getActiveConversation();

  if (!activeChat) {
    return;
  }

  const conversationId = activeChat.id;

  userInput.value = "";
  sendButton.disabled = true;

  let typingMessage = null;

  try {
    const userSaved = await addMessage("user", message);

    if (!userSaved) {
      return;
    }

    typingMessage = document.createElement("div");
    typingMessage.classList.add("bot-message");
    typingMessage.textContent = "🤖 Bot is typing...";

    chatMessages.appendChild(typingMessage);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    const data = await apiRequest("/chat", "POST", {
      message: message,
    });

    typingMessage.remove();
    typingMessage = null;

    const reply = data.reply;

    const targetChat = conversations.find((chat) => chat.id === conversationId);

    if (!targetChat) {
      return;
    }

    const botMessage = {
      role: "bot",
      text: reply,
      time: getCurrentTime(),
    };

    targetChat.messages.push(botMessage);

    const botSaved = await saveConversation(targetChat);

    if (!botSaved) {
      return;
    }

    if (activeConversationId === conversationId) {
      await typeBotMessage(reply, conversationId);
    }

    renderChatHistory();
  } catch (error) {
    console.error("Chatbot Error:", error);
    alert("Something went wrong. Please try again.");
    renderActiveChat();
  } finally {
    if (typingMessage) {
      typingMessage.remove();
    }

    sendButton.disabled = false;
    userInput.focus();
  }
});

// ========================================
// 21. SEARCH CHAT HISTORY
// ========================================

historySearch.addEventListener("input", function () {
  renderChatHistory();
});

// ========================================
// 22. PROFILE MENU
// ========================================

profileButton.addEventListener("click", function () {
  profileMenu.classList.toggle("hidden");
});

document.addEventListener("click", function (event) {
  if (
    !profileButton.contains(event.target) &&
    !profileMenu.contains(event.target)
  ) {
    profileMenu.classList.add("hidden");
  }
});

// ========================================
// 23. SETTINGS BUTTON
// ========================================

settingsButton.addEventListener("click", function () {
  window.location.href = "/settings";
});

// ========================================
// 24. SIDEBAR TOGGLE
// ========================================

sidebarToggle.addEventListener("click", function () {
  sidebar.classList.toggle("sidebar-collapsed");
});

// ========================================
// 25. SIDEBAR MENU PLACEHOLDERS
// ========================================

imagesButton.addEventListener("click", function () {
  alert("Images feature is coming soon!");
});

libraryButton.addEventListener("click", function () {
  alert("Library feature is coming soon!");
});

pluginsButton.addEventListener("click", function () {
  alert("Plugins feature is coming soon!");
});

moreButton.addEventListener("click", function () {
  alert("More options are coming soon!");
});

// ========================================
// 26. APPLY SAVED THEME
// ========================================

if (localStorage.getItem("chatbot_theme") === "light") {
  document.body.classList.add("light-theme");
}

// ========================================
// 27. START APPLICATION
// ========================================

loadConversations();
// Export Current Chat
function exportChat() {
  if (!activeConversationId) {
    alert("Please select a chat first!");
    return;
  }

  const conversation = conversations.find(
    (chat) => chat.id === activeConversationId,
  );

  if (!conversation || conversation.messages.length === 0) {
    alert("No messages available to export!");
    return;
  }

  let chatText = "MY AI CHATBOT - CONVERSATION\n";
  chatText += "================================\n\n";

  conversation.messages.forEach((message) => {
    chatText += message.role.toUpperCase() + ":\n";
    chatText += message.text + "\n\n";
  });

  const file = new Blob([chatText], {
    type: "text/plain",
  });

  const link = document.createElement("a");

  link.href = URL.createObjectURL(file);
  link.download = "chatbot-conversation.txt";

  link.click();

  URL.revokeObjectURL(link.href);
}

// Export Button Event
const exportButton = document.getElementById("export-chat");

if (exportButton) {
  exportButton.addEventListener("click", exportChat);
}
