const byId = (id) => document.getElementById(id);

async function submit(path, payload) {
  const token = byId("access").value;
  if (!token) throw new Error("Enter the preview access token.");
  const response = await fetch(path, {
    method: "POST",
    headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (response.status === 401) throw new Error("Check the preview access token.");
  if (!response.ok) throw new Error("The request could not be completed. Please try again.");
  return response.json();
}

function onSubmit(formId, statusId, action) {
  byId(formId).addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = event.currentTarget.querySelector("button");
    const status = byId(statusId);
    button.disabled = true;
    status.textContent = "Working…";
    try {
      status.textContent = await action();
    } catch (error) {
      status.textContent = error.message;
    } finally {
      button.disabled = false;
    }
  });
}

onSubmit("question", "answer", async () => {
  const sources = byId("sources");
  sources.replaceChildren();
  const result = await submit("/preview/assistant", { message: byId("message").value });
  for (const source of result.sources) {
    const url = new URL(source.url);
    if (url.origin !== "https://advantageaisolutions.pro") continue;
    const row = document.createElement("li");
    const link = document.createElement("a");
    link.href = url.href;
    link.textContent = source.title;
    row.append(link);
    sources.append(row);
  }
  return result.answer;
});

onSubmit("intake", "outcome", async () => {
  const booking = byId("booking");
  booking.hidden = true;
  booking.removeAttribute("href");
  const result = await submit("/preview/leads", {
    email: byId("email").value,
    need: byId("need").value,
    timeline: byId("timeline").value,
    consent_to_contact: byId("consent").checked,
  });
  if (result.booking_url) {
    booking.href = result.booking_url;
    booking.hidden = false;
    return "Choose an available time on Calendly to complete your booking.";
  }
  if (result.qualification === "consultation_ready") return "The consultation calendar is unavailable in this preview.";
  if (result.crm === "synced") return "Your inquiry was received for follow-up.";
  return "Your inquiry would be routed for follow-up. This preview did not submit it.";
});
