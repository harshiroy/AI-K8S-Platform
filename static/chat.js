const form = document.getElementById("chatForm");
const input = document.getElementById("messageInput");
const history = document.getElementById("chatHistory");
const sendButton = document.getElementById("sendButton");

function addMessage(role, text) {
  const message = document.createElement("article");
  message.className = `message ${role}`;

  const label = document.createElement("span");
  label.className = "label";
  label.textContent = role === "user" ? "You" : "AI";

  const body = document.createElement("p");
  body.textContent = text;

  message.appendChild(label);
  message.appendChild(body);
  history.appendChild(message);
  history.scrollTop = history.scrollHeight;
  return message;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const text = input.value.trim();
  if (!text) return;

  addMessage("user", text);
  input.value = "";
  input.disabled = true;
  sendButton.disabled = true;
  const loading = addMessage("assistant", "Analyzing Kubernetes status and metrics...");

  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text }),
    });

    const data = await response.json();
    loading.querySelector("p").textContent = data.answer || "No answer returned.";
  } catch (error) {
    loading.querySelector("p").textContent = `Chat request failed: ${error}`;
  } finally {
    input.disabled = false;
    sendButton.disabled = false;
    input.focus();
  }
});
