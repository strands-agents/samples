const chatStorageKey = "strands-support-workshop-chat";
let chat = localStorage.getItem(chatStorageKey);
if (!chat) {
  chat = crypto.randomUUID();
  localStorage.setItem(chatStorageKey, chat);
}

const transcript = document.getElementById("transcript");
const composer = document.getElementById("composer");
const prompt = document.getElementById("prompt");
const suggestions = document.getElementById("suggestions");
let sendInFlight = false;

const renderers = {
  text: (component) => el("p", { class: "text" }, component.content),

  status: (component) =>
    el(
      "article",
      { class: "card status" },
      el(
        "div",
        { class: "status-heading" },
        el("span", { class: "label" }, component.order_id || component.orderId),
        el("strong", {}, component.status),
      ),
      el(
        "dl",
        {},
        el(
          "div",
          {},
          el("dt", {}, "Expected"),
          el("dd", {}, component.expected_delivery || component.expectedDelivery),
        ),
        el(
          "div",
          {},
          el("dt", {}, "Next action"),
          el("dd", {}, component.next_action || component.nextAction),
        ),
      ),
    ),

  form: (component) => {
    const form = el(
      "form",
      { class: "card form" },
      el("h2", {}, component.title),
      ...component.fields.map(renderField),
      el("button", { type: "submit" }, component.submit || "Submit"),
    );
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const values = Object.fromEntries(new FormData(form));
      form.querySelectorAll("input, select, button").forEach((node) => {
        node.disabled = true;
      });
      sendAction(
        component.action,
        values,
        component.submit || "Submitted",
      );
    });
    return form;
  },

  button: (component) => {
    const button = el("button", { type: "button", class: "action" }, component.label);
    button.addEventListener("click", () => {
      button.disabled = true;
      sendAction(component.action, component.values || {}, component.label);
    });
    return button;
  },
};

function renderField(field) {
  const control =
    field.kind === "select"
      ? el(
          "select",
          { name: field.name },
          ...(field.options || []).map((option) =>
            el("option", { selected: option === field.value }, option),
          ),
        )
      : el("input", { name: field.name, type: "text", value: field.value || "" });
  return el("label", {}, field.label, control);
}

function renderComponent(component) {
  const render = renderers[component.type];
  if (!render) {
    console.warn("No renderer for component type", component.type);
    return null;
  }
  return render(component);
}

function sendAction(action, values, label) {
  send(`[ui action] ${action} ${JSON.stringify(values)}`, label);
}

async function send(message, label = message) {
  if (sendInFlight) return;
  sendInFlight = true;
  suggestions.hidden = true;
  addTurn("user", el("p", {}, label));
  const pending = addTurn("agent", el("p", { class: "thinking" }, "Thinking..."));
  setBusy(true);

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat, message }),
    });
    const { text, ui, error } = await response.json();
    if (!response.ok) throw new Error(error || `HTTP ${response.status}`);
    pending.replaceChildren(
      ...[text && el("p", {}, text), ...ui.map(renderComponent)].filter(Boolean),
    );
  } catch (error) {
    pending.replaceChildren(el("p", { class: "error" }, error.message));
  } finally {
    sendInFlight = false;
    setBusy(false);
  }
}

function addTurn(role, ...children) {
  const turn = el("div", { class: `turn ${role}` }, ...children);
  transcript.append(turn);
  turn.scrollIntoView({ behavior: "smooth", block: "end" });
  return turn;
}

function setBusy(busy) {
  document
    .querySelectorAll(
      "#composer input, #composer button, #suggestions button, " +
        "#transcript input, #transcript select, #transcript button",
    )
    .forEach((node) => {
      if (busy) {
        node.dataset.disabledBeforeBusy = String(node.disabled);
        node.disabled = true;
        return;
      }
      if (node.dataset.disabledBeforeBusy !== undefined) {
        node.disabled = node.dataset.disabledBeforeBusy === "true";
        delete node.dataset.disabledBeforeBusy;
      }
    });
  if (!busy) prompt.focus();
}

composer.addEventListener("submit", (event) => {
  event.preventDefault();
  const message = prompt.value.trim();
  if (!message) return;
  prompt.value = "";
  send(message);
});

suggestions.querySelectorAll("button").forEach((button) => {
  button.addEventListener("click", () => send(button.textContent));
});

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === null || value === undefined || value === false) continue;
    node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of children) {
    if (child === null || child === undefined || child === false || child === "") continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}
