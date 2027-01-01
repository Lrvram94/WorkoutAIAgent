"use strict";

const form = document.querySelector("#workout-form");
const saveButton = document.querySelector("#save-button");
const formMessage = document.querySelector("#form-message");
const appError = document.querySelector("#app-error");
const historyMessage = document.querySelector("#history-message");
const pastMessage = document.querySelector("#past-message");
const cancelEdit = document.querySelector("#cancel-edit");
const exerciseSelect = document.querySelector("#exercise");
const customExercise = document.querySelector("#custom-exercise");
const customExerciseField = document.querySelector("#custom-exercise-field");
const dateInput = document.querySelector("#date");
const progressSelect = document.querySelector("#progress-exercise");
const restoreFile = document.querySelector("#restore-file");
const backupMessage = document.querySelector("#backup-message");
let token = null;
let revision = null;
let editing = null;
let progressWorkouts = [];

function updateCustomExercise() {
  const isCustom = exerciseSelect.value === "custom";
  customExerciseField.hidden = !isCustom;
  customExercise.disabled = !isCustom;
  customExercise.required = isCustom;
}

exerciseSelect.addEventListener("change", updateCustomExercise);
dateInput.addEventListener("click", (event) => {
  const help = document.querySelector("#date-help");
  if (typeof dateInput.showPicker !== "function") {
    help.textContent = "Use the calendar icon or your keyboard to choose a date.";
    return;
  }
  try {
    dateInput.showPicker();
    event.preventDefault();
    help.textContent = "";
  } catch (error) {
    help.textContent = "Could not open the calendar. Use the calendar icon or your keyboard.";
  }
});

function localDate() {
  const now = new Date();
  return [
    now.getFullYear(),
    String(now.getMonth() + 1).padStart(2, "0"),
    String(now.getDate()).padStart(2, "0"),
  ].join("-");
}

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function renderPlan(days) {
  const container = document.querySelector("#plan");
  container.replaceChildren();
  for (const [index, day] of days.entries()) {
    const details = element("details", "day");
    details.open = index === 0;
    const summary = element("summary", "", `${day.day_name} · ${day.focus}`);
    summary.append(element("span", "", day.date));
    const list = element("ul");
    for (const exercise of day.exercises) {
      const item = element("li");
      item.append(element("strong", "", exercise.name));
      const weight =
        exercise.weight_kg === null ? "no logged weight" : `last logged ${exercise.weight_kg} kg`;
      item.append(element("span", "", `${exercise.sets} × ${exercise.reps} · ${weight}`));
      list.append(item);
    }
    details.append(summary, list);
    container.append(details);
  }
}

function renderHistory(workouts) {
  const container = document.querySelector("#history");
  container.replaceChildren();
  if (workouts.length === 0) {
    container.append(
      element("p", "empty", "Nothing logged yet. Your first exercise will show up here."),
    );
    return;
  }
  for (const workout of workouts) {
    const article = element("article", "history-entry");
    const heading = element("div", "history-top");
    heading.append(element("span", "", workout.exercise), element("time", "", workout.date));
    article.append(
      heading,
      element(
        "p",
        "history-meta",
        `${workout.sets} × ${workout.reps} · ${workout.weight_kg} kg · effort ${workout.rpe}/10`,
      ),
    );
    if (workout.notes) article.append(element("p", "history-notes", workout.notes));
    article.append(historyActions(workout));
    container.append(article);
  }
}

function historyActions(workout) {
  const actions = element("div", "history-actions");
  const edit = element("button", "", "Edit");
  edit.type = "button";
  edit.setAttribute("aria-label", `Edit ${workout.exercise} on ${workout.date}`);
  edit.addEventListener("click", () => startEdit(workout));
  const remove = element("button", "delete-button", "Delete");
  remove.type = "button";
  remove.setAttribute("aria-label", `Delete ${workout.exercise} on ${workout.date}`);
  remove.addEventListener("click", () => deleteWorkout(workout));
  actions.append(edit, remove);
  return actions;
}

function renderPastWorkouts(days) {
  const container = document.querySelector("#past-workouts");
  const hadDays = container.querySelector("details") !== null;
  const expanded = new Set(
    [...container.querySelectorAll("details[open]")].map((day) => day.dataset.date),
  );
  container.replaceChildren();
  if (days.length === 0) {
    container.append(element("p", "empty", "No workouts logged yet."));
    return;
  }
  for (const [index, day] of days.entries()) {
    const details = element("details", "past-day");
    details.dataset.date = day.date;
    details.open = hadDays ? expanded.has(day.date) : index === 0;
    const summary = element("summary", "", day.date);
    const count = day.workouts.length;
    summary.append(element("span", "", `${count} ${count === 1 ? "exercise" : "exercises"}`));
    const entries = element("div", "past-entries");
    for (const workout of day.workouts) {
      const article = element("article", "history-entry");
      article.append(element("div", "history-top", workout.exercise));
      article.append(
        element(
          "p",
          "history-meta",
          `${workout.sets} × ${workout.reps} · ${workout.weight_kg} kg · effort ${workout.rpe}/10`,
        ),
      );
      if (workout.notes) article.append(element("p", "history-notes", workout.notes));
      article.append(historyActions(workout));
      entries.append(article);
    }
    details.append(summary, entries);
    container.append(details);
  }
}

function chart(entries, field, title, unit) {
  const section = element("section", "progress-chart");
  section.append(element("h3", "", title));
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 480 140");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `${title} over time. Exact values are listed in the table below.`);
  const values = entries.map((entry) => entry[field]);
  const min = values.reduce((a, b) => Math.min(a, b));
  const max = values.reduce((a, b) => Math.max(a, b));
  const points = entries.map((entry, index) => {
    const x = entries.length === 1 ? 250 : 44 + (index * 420) / (entries.length - 1);
    const y = min === max ? 65 : 110 - ((entry[field] - min) * 90) / (max - min);
    return { x, y, entry };
  });
  const line = document.createElementNS(svg.namespaceURI, "polyline");
  line.setAttribute("points", points.map((point) => `${point.x},${point.y}`).join(" "));
  svg.append(line);
  for (const point of points) {
    const dot = document.createElementNS(svg.namespaceURI, "circle");
    dot.setAttribute("cx", point.x);
    dot.setAttribute("cy", point.y);
    dot.setAttribute("r", "3");
    const tooltip = document.createElementNS(svg.namespaceURI, "title");
    tooltip.textContent = `${point.entry.date.slice(0, 10)}: ${point.entry[field]}${unit}`;
    dot.append(tooltip);
    svg.append(dot);
  }
  for (const [x, y, label, anchor] of [
    [40, 15, `${max}${unit}`, "end"],
    [40, 115, `${min}${unit}`, "end"],
    [44, 135, entries[0].date.slice(0, 10), "start"],
    [464, 135, entries[entries.length - 1].date.slice(0, 10), "end"],
  ]) {
    const text = document.createElementNS(svg.namespaceURI, "text");
    text.setAttribute("x", x);
    text.setAttribute("y", y);
    text.setAttribute("text-anchor", anchor);
    text.textContent = label;
    svg.append(text);
  }
  section.append(svg);
  return section;
}

function renderProgress() {
  const container = document.querySelector("#progress-results");
  container.replaceChildren();
  const selected = progressSelect.value;
  const entries = progressWorkouts.filter(
    (entry) => entry.exercise.trim().toLowerCase() === selected,
  );
  entries.sort((a, b) => a.date.localeCompare(b.date) || a.index - b.index);
  if (!entries.length) {
    container.append(element("p", "empty", "Log an exercise to see your progress."));
    return;
  }
  container.append(
    chart(entries, "weight_kg", "Weight", " kg"),
    chart(entries, "reps", "Reps per set", ""),
  );
  const wrap = element("div", "progress-table-wrap");
  const table = element("table", "progress-table");
  const head = element("thead");
  const heading = element("tr");
  for (const name of ["Date", "Weight", "Reps / set", "Sets"])
    heading.append(element("th", "", name));
  head.append(heading);
  const body = element("tbody");
  for (const entry of [...entries].reverse()) {
    const row = element("tr");
    for (const value of [
      entry.date.slice(0, 10),
      `${entry.weight_kg} kg`,
      entry.reps,
      entry.sets,
    ]) {
      row.append(element("td", "", String(value)));
    }
    body.append(row);
  }
  table.append(head, body);
  wrap.append(table);
  container.append(wrap);
}

function updateProgress(days) {
  progressWorkouts = days.flatMap((day) => day.workouts);
  const names = new Map();
  for (const workout of progressWorkouts) {
    const name = workout.exercise.trim();
    if (name && !names.has(name.toLowerCase())) names.set(name.toLowerCase(), name);
  }
  const selected = progressSelect.value;
  const options = [...names.entries()]
    .sort((a, b) => a[1].localeCompare(b[1]))
    .map(([key, name]) => {
      const option = element("option", "", name);
      option.value = key;
      return option;
    });
  if (!options.length) {
    const empty = element("option", "", "No exercises logged yet");
    empty.value = "";
    options.push(empty);
  }
  progressSelect.replaceChildren(...options);
  progressSelect.disabled = names.size === 0;
  if (names.has(selected)) progressSelect.value = selected;
  renderProgress();
}

progressSelect.addEventListener("change", renderProgress);

function resetForm() {
  form.reset();
  exerciseSelect.value = "";
  dateInput.value = localDate();
  updateCustomExercise();
  editing = null;
  document.querySelector("#log-title").textContent = "Log a workout";
  saveButton.textContent = "Save exercise";
  cancelEdit.hidden = true;
}

function startEdit(workout) {
  if (editing && !window.confirm("Discard your current unsaved changes?")) return;
  editing = { index: workout.index, revision };
  const selected = [...exerciseSelect.options].find(
    (option) =>
      option.value.startsWith("exercise:") &&
      option.value.slice(9).toLowerCase() === workout.exercise.trim().toLowerCase(),
  );
  exerciseSelect.value = selected ? selected.value : "custom";
  customExercise.value = selected ? "" : workout.exercise;
  updateCustomExercise();
  for (const name of ["date", "sets", "reps", "weight_kg", "rpe", "notes"]) {
    form.elements.namedItem(name).value =
      name === "date" ? workout.date.slice(0, 10) : workout[name];
  }
  document.querySelector("#log-title").textContent = "Edit workout";
  saveButton.textContent = "Save changes";
  cancelEdit.hidden = false;
  formMessage.textContent = "Editing an existing entry.";
  formMessage.classList.remove("error-text");
  form.elements.namedItem("exercise").focus();
}

cancelEdit.addEventListener("click", () => {
  resetForm();
  formMessage.textContent = "Editing cancelled.";
});

async function sendWorkout(path, payload) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Workout-Token": token },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Could not save your workout.");
}

function showHistoryMessage(message, isError = false) {
  for (const target of [historyMessage, pastMessage]) {
    target.textContent = message;
    target.classList.toggle("error-text", isError);
  }
}

async function deleteWorkout(workout) {
  if (editing) {
    showHistoryMessage("Finish or cancel editing before deleting an entry.", true);
    return;
  }
  if (!window.confirm(`Delete ${workout.exercise} from ${workout.date}? This cannot be undone.`))
    return;
  showHistoryMessage("Deleting…");
  try {
    await sendWorkout("/api/workouts/delete", { index: workout.index, revision });
  } catch (error) {
    showHistoryMessage(`Could not delete: ${error.message}`, true);
    return;
  }
  showHistoryMessage("Exercise deleted.");
  try {
    await loadState();
  } catch (error) {
    showHistoryMessage(
      `Exercise deleted, but the display could not refresh: ${error.message}`,
      true,
    );
  }
}

async function loadState() {
  const response = await fetch("/api/state", { cache: "no-store" });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Could not load workout data.");
  token = data.token;
  revision = data.revision;
  const selectedValue = exerciseSelect.value;
  const placeholder = element("option", "", "Choose an exercise");
  placeholder.value = "";
  placeholder.disabled = true;
  const groups = data.exercise_groups.map((group) => {
    const optgroup = element("optgroup");
    optgroup.label = group.name;
    for (const name of group.exercises) {
      const option = element("option", "", name);
      option.value = `exercise:${name}`;
      optgroup.append(option);
    }
    return optgroup;
  });
  const customOption = element("option", "", "Other — add a custom exercise");
  customOption.value = "custom";
  exerciseSelect.replaceChildren(placeholder, ...groups, customOption);
  exerciseSelect.value = selectedValue || "";
  updateCustomExercise();
  renderPlan(data.plan);
  renderHistory(data.history);
  renderPastWorkouts(data.past_workouts);
  updateProgress(data.past_workouts);
  restoreFile.disabled = false;
  appError.hidden = true;
}

document.querySelector("#download-backup").addEventListener("click", async () => {
  backupMessage.classList.remove("error-text");
  backupMessage.textContent = "Preparing backup…";
  try {
    const response = await fetch("/api/backup", { cache: "no-store" });
    if (!response.ok) {
      const data = await response.json();
      throw new Error(data.error || "Could not download backup.");
    }
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = url;
    link.download = `workouts-${localDate()}.csv`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    backupMessage.textContent = "Backup downloaded. Store it somewhere safe.";
  } catch (error) {
    backupMessage.textContent = `Could not download backup: ${error.message}`;
    backupMessage.classList.add("error-text");
  }
});

restoreFile.addEventListener("change", async () => {
  const file = restoreFile.files[0];
  if (!file) return;
  if (editing) {
    backupMessage.textContent = "Finish or cancel editing before restoring a backup.";
    backupMessage.classList.add("error-text");
    restoreFile.value = "";
    return;
  }
  if (
    !window.confirm(
      "Restore this backup? It will replace ALL current workouts. Download a backup first if you want to keep them.",
    )
  ) {
    restoreFile.value = "";
    return;
  }
  const restoreRevision = revision;
  restoreFile.disabled = true;
  backupMessage.textContent = "Restoring…";
  backupMessage.classList.remove("error-text");
  try {
    await sendWorkout("/api/backup/restore", { revision: restoreRevision, csv: await file.text() });
    backupMessage.textContent = "Backup restored.";
    try {
      await loadState();
    } catch (error) {
      backupMessage.textContent = `Backup restored, but the display could not refresh: ${error.message}`;
      backupMessage.classList.add("error-text");
    }
  } catch (error) {
    backupMessage.textContent = `Could not restore backup: ${error.message}`;
    backupMessage.classList.add("error-text");
  } finally {
    restoreFile.value = "";
    restoreFile.disabled = false;
  }
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!form.reportValidity() || !token) return;
  const values = new FormData(form);
  const workout = {
    date: values.get("date"),
    exercise:
      values.get("exercise") === "custom"
        ? values.get("custom_exercise").trim()
        : values.get("exercise").slice(9).trim(),
    sets: Number(values.get("sets")),
    reps: Number(values.get("reps")),
    weight_kg: Number(values.get("weight_kg")),
    rpe: Number(values.get("rpe")),
    notes: values.get("notes").trim(),
  };
  if (!workout.exercise) {
    formMessage.textContent = "Please enter an exercise name.";
    formMessage.classList.add("error-text");
    return;
  }
  saveButton.disabled = true;
  formMessage.textContent = "Saving…";
  formMessage.classList.remove("error-text");
  try {
    const wasEditing = editing !== null;
    await sendWorkout(
      wasEditing ? "/api/workouts/update" : "/api/workouts",
      wasEditing ? { ...editing, workout } : workout,
    );
    resetForm();
    formMessage.textContent = wasEditing
      ? "Changes saved."
      : "Saved! Your exercise is in recent activity.";
    try {
      await loadState();
    } catch (error) {
      appError.textContent = `Workout saved, but the display could not refresh: ${error.message}`;
      appError.hidden = false;
    }
  } catch (error) {
    formMessage.textContent = `Could not save: ${error.message}`;
    formMessage.classList.add("error-text");
  } finally {
    saveButton.disabled = false;
  }
});

dateInput.value = localDate();
saveButton.disabled = true;
loadState()
  .then(() => {
    saveButton.disabled = false;
  })
  .catch((error) => {
    appError.textContent = `Could not load the app: ${error.message}. Check the terminal and refresh.`;
    appError.hidden = false;
  });
