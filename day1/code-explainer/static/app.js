const form = document.querySelector("#explain-form");
const input = document.querySelector("#code-input");
const button = document.querySelector("#explain-button");
const results = document.querySelector("#results");
const emptyState = document.querySelector("#empty-state");
const errorMessage = document.querySelector("#error-message");
const content = document.querySelector("#explanation-content");

function addDetail(list, item, primaryText) {
  const row = document.createElement("li");
  row.className = "detail-item";
  const name = document.createElement("span");
  name.className = "detail-name";
  name.textContent = primaryText;
  const description = document.createElement("span");
  description.className = "detail-description";
  description.textContent = `Line ${item.line} · ${item.explanation}`;
  row.append(name, description);
  list.append(row);
}

function renderExplanation(data) {
  document.querySelector("#purpose").textContent = data.purpose;
  const lineList = document.querySelector("#line-list");
  lineList.replaceChildren();
  for (const item of data.lines) {
    const row = document.createElement("li");
    row.className = "line-item";
    const number = document.createElement("span");
    number.className = "line-number";
    number.textContent = item.line;
    const body = document.createElement("span");
    body.className = "line-content";
    const code = document.createElement("code");
    code.className = "line-code";
    code.textContent = item.code || " ";
    const explanation = document.createElement("span");
    explanation.className = "line-explanation";
    explanation.textContent = item.explanation;
    body.append(code, explanation);
    row.append(number, body);
    lineList.append(row);
  }

  const functionList = document.querySelector("#function-list");
  functionList.replaceChildren();
  for (const item of data.functions) addDetail(functionList, item, item.signature);
  document.querySelector("#functions-section").hidden = data.functions.length === 0;

  const variableList = document.querySelector("#variable-list");
  variableList.replaceChildren();
  for (const item of data.variables) addDetail(variableList, item, item.name);
  document.querySelector("#variables-section").hidden = data.variables.length === 0;

  errorMessage.hidden = true;
  emptyState.hidden = true;
  content.hidden = false;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  button.disabled = true;
  button.querySelector("span").textContent = "Explaining…";
  results.setAttribute("aria-busy", "true");
  errorMessage.hidden = true;

  try {
    const response = await fetch("/api/explain", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code: input.value }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Could not explain this code.");
    renderExplanation(data);
  } catch (error) {
    content.hidden = true;
    emptyState.hidden = true;
    errorMessage.textContent = error.message || "Could not reach the explainer. Is the server running?";
    errorMessage.hidden = false;
  } finally {
    button.disabled = false;
    button.querySelector("span").textContent = "Explain Code";
    results.setAttribute("aria-busy", "false");
  }
});
