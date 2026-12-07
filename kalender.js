"use strict";

const form = document.querySelector("form");
const result = document.querySelector("#ergebnis");
const dateFormat = new Intl.DateTimeFormat("de-DE", {
  weekday: "short", day: "2-digit", month: "2-digit", year: "numeric", timeZone: "UTC"
});

function normalize(name) {
  return name.trim().toLowerCase().replaceAll("ß", "ss").replaceAll("strasse", "str.").replace(/\s+/g, " ");
}

function collections(codes, routes, start) {
  const days = new Map();
  const columns = { Restabfall: 0, Biogut: 0, Wertstoffe: 1, Papier: 2 };
  for (const [kind, column] of Object.entries(columns)) {
    for (const day of routes[kind][codes[column]]) {
      if (day < start) continue;
      if (!days.has(day)) days.set(day, []);
      days.get(day).push(kind);
    }
  }
  return [...days.keys()].sort().map(day => [day, days.get(day)]);
}

function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

function show(streets, routes) {
  const key = normalize(form.elements.strasse.value);
  const start = form.elements.ab.value;
  if (!key || !form.checkValidity()) {
    result.textContent = "Bitte eine Straße und ein gültiges Datum für 2026 eingeben.";
    return;
  }
  const names = Object.keys(streets);
  const exact = names.find(name => normalize(name) === key);
  const matches = exact ? [exact] : names.filter(name => normalize(name).includes(key));
  if (!matches.length) {
    result.textContent = "Keine passende Straße im Kalender gefunden.";
    return;
  }
  if (matches.length > 1) {
    const list = document.createElement("ul");
    for (const name of matches) {
      const link = element("a", name);
      link.href = "?" + new URLSearchParams({ strasse: name, ab: start });
      const item = document.createElement("li");
      item.append(link);
      list.append(item);
    }
    result.replaceChildren(element("h2", "Straße oder Abschnitt auswählen"), list);
    return;
  }
  const name = matches[0];
  const dates = collections(streets[name], routes, start);
  result.replaceChildren(element("h2", name));
  if (!dates.length) {
    result.append(element("p", "Ab diesem Datum sind für 2026 keine weiteren Abholungen eingetragen."));
    return;
  }
  const table = document.createElement("table");
  table.createTHead().insertRow().append(element("th", "Abfuhrtag"), element("th", "Abfallart"));
  const body = table.createTBody();
  for (const [day, kinds] of dates) {
    body.insertRow().append(element("td", dateFormat.format(new Date(day))), element("td", kinds.join(", ")));
  }
  result.append(table);
}

async function load(file) {
  const response = await fetch("./data/" + file);
  if (!response.ok) throw new Error(file);
  return response.json();
}

async function init() {
  const params = new URLSearchParams(location.search);
  const today = new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Berlin" }).format(new Date());
  form.elements.ab.value = params.get("ab") ?? (today.startsWith("2026-") ? today : "2026-01-01");
  form.elements.strasse.value = params.get("strasse") ?? "";
  const [streets, routes] = await Promise.all([load("strassen.json"), load("touren.json")]);
  const list = document.querySelector("#strassen");
  for (const name of Object.keys(streets)) list.append(new Option(name, name));
  form.querySelector("button").disabled = false;
  if (params.has("strasse") || params.has("ab")) show(streets, routes);
}

init().catch(() => {
  result.textContent = "Die Straßensuche ist derzeit nicht verfügbar. Die Abfuhrtermine findest du im oben verlinkten Kalender der Stadt.";
});
