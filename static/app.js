const API_BASE = window.location.origin;
let pollInterval = null;

// Show/hide recipient input based on channel selection
document.getElementById("notifChannel").addEventListener("change", (e) => {
    const recipient = document.getElementById("notifRecipient");
    if (e.target.value) {
        recipient.classList.remove("hidden");
        recipient.placeholder = e.target.value === "email" ? "email@example.com" : "Telegram chat ID";
    } else {
        recipient.classList.add("hidden");
    }
});

async function submitTask() {
    const apiKey = document.getElementById("apiKey").value.trim();
    const input = document.getElementById("userInput").value.trim();
    const channel = document.getElementById("notifChannel").value;
    const recipient = document.getElementById("notifRecipient").value.trim();

    if (!apiKey) {
        alert("Please enter your API key.");
        return;
    }
    if (!input) {
        alert("Please enter a command.");
        return;
    }

    const btn = document.getElementById("submitBtn");
    btn.disabled = true;
    btn.textContent = "Submitting...";

    try {
        const body = { input };
        if (channel) body.notification_channel = channel;
        if (recipient) body.notification_recipient = recipient;

        const resp = await fetch(`${API_BASE}/api/tasks`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-API-Key": apiKey,
            },
            body: JSON.stringify(body),
        });

        if (!resp.ok) {
            const err = await resp.json().catch(() => ({}));
            throw new Error(err.detail || `HTTP ${resp.status}`);
        }

        document.getElementById("userInput").value = "";
        loadTasks();
        startPolling();
    } catch (e) {
        alert(`Error: ${e.message}`);
    } finally {
        btn.disabled = false;
        btn.textContent = "Run Task";
    }
}

async function loadTasks() {
    const apiKey = document.getElementById("apiKey").value.trim();
    if (!apiKey) return;

    try {
        const resp = await fetch(`${API_BASE}/api/tasks?limit=50`, {
            headers: { "X-API-Key": apiKey },
        });

        if (!resp.ok) return;
        const data = await resp.json();
        renderTasks(data.tasks);

        // Stop polling if all tasks are terminal
        const active = data.tasks.some((t) =>
            ["pending", "planning", "executing"].includes(t.status)
        );
        if (!active && pollInterval) {
            clearInterval(pollInterval);
            pollInterval = null;
        }
    } catch {
        // Silently fail on poll
    }
}

function renderTasks(tasks) {
    const container = document.getElementById("tasksList");
    if (!tasks.length) {
        container.innerHTML = '<p class="empty-state">No tasks yet. Submit a command above.</p>';
        return;
    }

    container.innerHTML = tasks
        .map(
            (t) => `
        <div class="task-card" onclick="showDetail('${t.id}')">
            <span class="task-input">${escapeHtml(t.user_input)}</span>
            <span class="task-time">${formatTime(t.created_at)}</span>
            <span class="status-badge status-${t.status}">${t.status}</span>
        </div>
    `
        )
        .join("");
}

async function showDetail(taskId) {
    const apiKey = document.getElementById("apiKey").value.trim();
    if (!apiKey) return;

    try {
        const resp = await fetch(`${API_BASE}/api/tasks/${taskId}`, {
            headers: { "X-API-Key": apiKey },
        });
        if (!resp.ok) return;
        const task = await resp.json();

        const content = document.getElementById("detailContent");
        content.innerHTML = `
            <div class="detail-field">
                <label>Input</label>
                <p>${escapeHtml(task.user_input)}</p>
            </div>
            <div class="detail-field">
                <label>Status</label>
                <span class="status-badge status-${task.status}">${task.status}</span>
            </div>
            ${task.plan ? `<div class="detail-field"><label>Plan</label><pre>${escapeHtml(JSON.stringify(task.plan, null, 2))}</pre></div>` : ""}
            ${task.workflow_id ? `<div class="detail-field"><label>Workflow ID</label><p>${task.workflow_id}</p></div>` : ""}
            ${task.execution_id ? `<div class="detail-field"><label>Execution ID</label><p>${task.execution_id}</p></div>` : ""}
            ${task.result ? `<div class="detail-field"><label>Result</label><pre>${escapeHtml(JSON.stringify(task.result, null, 2))}</pre></div>` : ""}
            ${task.error ? `<div class="detail-field"><label>Error</label><pre style="color:#f85149">${escapeHtml(task.error)}</pre></div>` : ""}
            <div class="detail-field">
                <label>Created</label>
                <p>${new Date(task.created_at).toLocaleString()}</p>
            </div>
        `;

        document.getElementById("taskDetail").classList.remove("hidden");
    } catch {
        // ignore
    }
}

function closeDetail() {
    document.getElementById("taskDetail").classList.add("hidden");
}

function startPolling() {
    if (pollInterval) return;
    pollInterval = setInterval(loadTasks, 3000);
}

function formatTime(iso) {
    const d = new Date(iso);
    return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

// Initial load on key entry
document.getElementById("apiKey").addEventListener("change", loadTasks);
