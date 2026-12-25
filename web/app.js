"use strict";

const form = document.querySelector("#workout-form");
const saveButton = document.querySelector("#save-button");
const formMessage = document.querySelector("#form-message");
const appError = document.querySelector("#app-error");
let token = null;

function localDate() {
  const now = new Date();
  return [now.getFullYear(), String(now.getMonth() + 1).padStart(2, "0"),
    String(now.getDate()).padStart(2, "0")].join("-");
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
      const weight = exercise.weight_kg === null
        ? "no logged weight" : `last logged ${exercise.weight_kg} kg`;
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
    container.append(element("p", "empty", "Nothing logged yet. Your first exercise will show up here."));
    return;
  }
  for (const workout of workouts) {
    const article = element("article", "history-entry");
    const heading = element("div", "history-top");
    heading.append(element("span", "", workout.exercise), element("time", "", workout.date));
    article.append(heading, element("p", "history-meta",
      `${workout.sets} × ${workout.reps} · ${workout.weight_kg} kg · effort ${workout.rpe}/10`));
    if (workout.notes) article.append(element("p", "history-notes", workout.notes));
    container.append(article);
  }
}

async function loadState() {
  const response = await fetch("/api/state", {cache: "no-store"});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Could not load workout data.");
  token = data.token;
  renderPlan(data.plan);
  renderHistory(data.history);
  appError.hidden = true;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!form.reportValidity() || !token) return;
  const values = new FormData(form);
  const workout = {
    date: values.get("date"),
    exercise: values.get("exercise").trim(),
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
    const response = await fetch("/api/workouts", {
      method: "POST",
      headers: {"Content-Type": "application/json", "X-Workout-Token": token},
      body: JSON.stringify(workout),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Could not save your workout.");
    form.reset();
    document.querySelector("#date").value = localDate();
    formMessage.textContent = "Saved! Your exercise is in recent activity.";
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

document.querySelector("#date").value = localDate();
saveButton.disabled = true;
loadState().then(() => { saveButton.disabled = false; }).catch((error) => {
  appError.textContent = `Could not load the app: ${error.message}. Check the terminal and refresh.`;
  appError.hidden = false;
});
