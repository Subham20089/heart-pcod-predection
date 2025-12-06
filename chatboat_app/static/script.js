function addMessage(text, type) {
    const box = document.getElementById("chatBox");

    const div = document.createElement("div");
    div.className = "msg " + type;
    div.innerHTML = text;

    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
}

async function sendMessage() {
    const input = document.getElementById("msg");
    const message = input.value.trim();
    if (!message) return;

    addMessage(message, "user");
    input.value = "";

    const typing = document.createElement("div");
    typing.className = "msg bot";
    typing.id = "typing";
    typing.innerText = "Typing...";
    document.getElementById("chatBox").appendChild(typing);

    // FIXED URL
    const response = await fetch("/chatbot/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message })
    });

    const data = await response.json();

    const t = document.getElementById("typing");
    if (t) t.remove();

    addMessage(data.reply, "bot");
}
