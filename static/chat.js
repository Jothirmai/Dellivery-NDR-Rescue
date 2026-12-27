// Customer-only rendering. Never include private notes or copilot drafts.
const symbols = {
  back: "M20 12H4m7-7-7 7 7 7",
  dots: "M12 4h.1M12 12h.1M12 20h.1",
  parcel: "M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10M7.5 4.5l9 5V14",
  date: "M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2M7 3v4m10-4v4M3 10h18M8 15h3",
  tick: "M3 12l6 6L21 6",
  send: "M3 3l19 9-19 9 4-9zM7 12h15",
  sun: "M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5",
  moon: "M20 15A9 9 0 0 1 9 3a9 9 0 1 0 11 12Z",
  down: "M6 9l6 6 6-6",
  pin: "M19 10q0 5-7 12-7-7-7-12a7 7 0 0 1 14 0M14 10a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
  wallet: "M3 7h17v14H3V5l13-3v5m4 5h-6v4h6",
  chat: "M3 20l1-5a9 9 0 1 1 5 5zM8 10h8m-8 4h5",
  close: "M6 6l12 12M18 6L6 18",
  secure: "M12 2l8 3v6q0 7-8 11-8-4-8-11V5zM8 11l3 3 5-5",
  edit: "M4 20l1-5L17 3l4 4L9 19zM15 5l4 4",
};
const icon = (k) =>
  '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="' +
  symbols[k] +
  '"/></svg>';
const phone = $("phone"),
  thread = $("thread"),
  sheet = $("choices"),
  form = $("message"),
  entry = form.querySelector("input");
const ranges = ["morning", "afternoon", "evening"];
const words = {
  morning: ["Morning", "Subah", "सुबह", "காலை"],
  afternoon: ["Afternoon", "Dopahar", "दोपहर", "மதியம்"],
  evening: ["Evening", "Shaam", "शाम", "மாலை"],
  confirm: ["Confirm changes", "Confirm karein", "पुष्टि करें", "உறுதிப்படுத்தவும்"],
  book: [
    "Confirm delivery",
    "Delivery confirm karein",
    "डिलीवरी पक्की करें",
    "டெலிவரியை உறுதிசெய்க",
  ],
  change: ["Make changes", "Badlav karein", "बदलाव करें", "திருத்தவும்"],
  date: [
    "Choose date & time",
    "Din aur time chunein",
    "दिन और समय चुनें",
    "நாள் மற்றும் நேரம்",
  ],
  pay: ["Pay online", "Online payment", "ऑनलाइन भुगतान", "ஆன்லைனில் செலுத்து"],
  cod: [
    "Reschedule with COD",
    "COD ke saath doosra time",
    "नकद और नया समय",
    "வேறு நேரத்தில் பணம் செலுத்து",
  ],
  address: ["Edit address", "Address badlein", "पता सुधारें", "முகவரியை மாற்றவும்"],
  retry: ["Deliver again", "Dobara delivery", "फिर से डिलीवरी", "மீண்டும் டெலிவரி"],
  back: ["Return shipment", "Return karein", "वापस भेजें", "திருப்பி அனுப்பு"],
  unknown: [
    "I didn’t order this",
    "Maine order nahi kiya",
    "मैंने ऑर्डर नहीं किया",
    "நான் ஆர்டர் செய்யவில்லை",
  ],
  help: [
    "Talk to support",
    "Support se baat karein",
    "सहायता लें",
    "உதவி பெறவும்",
  ],
  report: ["Report an issue", "Issue batayein", "शिकायत करें", "புகார் அளிக்கவும்"],
};
const teluguLabels = {
  "morning": [
    "ఉదయం",
    "Udayam"
  ],
  "afternoon": [
    "మధ్యాహ్నం",
    "Madhyahnam"
  ],
  "evening": [
    "సాయంత్రం",
    "Sayantram"
  ],
  "confirm": [
    "నిర్ధారించండి",
    "Confirm cheyandi"
  ],
  "book": [
    "డెలివరీ నిర్ధారించండి",
    "Delivery confirm cheyandi"
  ],
  "change": [
    "మార్పులు చేయండి",
    "Changes cheyandi"
  ],
  "date": [
    "రోజు, సమయం ఎంచుకోండి",
    "Date & time select cheyandi"
  ],
  "pay": [
    "ఆన్‌లైన్‌లో చెల్లించండి",
    "Online pay cheyandi"
  ],
  "cod": [
    "నగదుతో మరో సమయం",
    "COD tho vere time"
  ],
  "address": [
    "చిరునామా మార్చండి",
    "Address marchandi"
  ],
  "retry": [
    "మళ్లీ డెలివరీ",
    "Malli delivery"
  ],
  "back": [
    "తిరిగి పంపండి",
    "Return cheyandi"
  ],
  "unknown": [
    "నేను ఆర్డర్ చేయలేదు",
    "Nenu order cheyaledu"
  ],
  "help": [
    "సహాయం కావాలి",
    "Support kavali"
  ],
  "report": [
    "ఫిర్యాదు చేయండి",
    "Issue cheppandi"
  ]
};
for (const [key, labels] of Object.entries(teluguLabels)) words[key].push(...labels);
const w = (k) =>
  words[k][["en", "hinglish", "hi", "ta", "te", "tenglish"].indexOf(c.lang)] || words[k][0];
const dateLabel = (d) =>
  new Date(d + "T12:00:00Z").toLocaleDateString(
    { hi: "hi-IN", ta: "ta-IN", te: "te-IN" }[c.lang] || "en-IN",
    {
      weekday: "short",
      day: "numeric",
      month: "short",
      timeZone: "Asia/Kolkata",
    },
  );
const quick = (msg, label, glyph = "chat", op = "send") =>
  '<button data-action="' +
  op +
  '" data-value="' +
  esc(msg) +
  '">' +
  icon(glyph) +
  esc(label) +
  "</button>";
const pageBtn = (op, label, ic) => quick("", label, ic, op);
let currentChat,
  expanded = false,
  selectedDay;
function openPhone() {
  if (id !== c?.id) return;
  if (currentChat !== id) {
    expanded = false;
    entry.value = "";
    currentChat = id;
  }
  phone.showModal();
  phoneUI();
}
function hideSheet() {
  sheet.hidden = true;
  sheet.innerHTML = "";
}
function panel(title, content) {
  sheet.innerHTML =
    '<div class="sheetHead"><b>' +
    esc(title) +
    '</b><button aria-label="Close options" data-action="hide">' +
    icon("close") +
    "</button></div>" +
    content;
  sheet.hidden = false;
}
function planCard() {
  const p = c.plan,
    a = p.address || c.address;
  const item = (i, k, v) =>
    '<div class="item">' +
    icon(i) +
    "<span><small>" +
    k +
    "</small>" +
    v +
    "</span></div>";
  const diff = (key) =>
    a[key] !== c.address[key]
      ? "<del>" +
        esc(c.address[key]) +
        "</del> <mark>" +
        esc(a[key]) +
        "</mark>"
      : esc(a[key]);
  if (p.rto)
    return item(
      "parcel",
      "Return to seller",
      esc(c.brand) + " · ••••" + esc(c.awb.slice(-4)),
    );
  return (
    (p.date || p.slot
      ? item(
          "date",
          "Delivery attempt",
          [p.date && dateLabel(p.date), p.slot && w(p.slot)]
            .filter(Boolean)
            .join(" · "),
        )
      : "") +
    item(
      "pin",
      "Delivery address",
      p.address
        ? ["line1", "landmark", "city", "pincode"]
            .filter((k) => a[k])
            .map(diff)
            .join(", ")
        : "Saved address · " + esc(a.city),
    ) +
    item(
      "wallet",
      "Payment · ₹" + Number(c.amount).toLocaleString("en-IN"),
      p.prepaid
        ? "Prepaid requested · Payment unverified"
        : c.payment === "COD"
          ? "Cash on delivery"
          : esc(c.payment),
    ) +
    (p.note ? item("chat", "Courier note", esc(p.note)) : "")
  );
}
function replies(k) {
  if (c.status !== "Open") return "";
  const p = c.plan,
    calendar = pageBtn("calendar", w("date"), "date");
  if (c.confirm)
    return (
      quick(
        "Confirm changes",
        p.rto
          ? "Confirm return"
          : p.prepaid
            ? "Confirm & request link"
            : p.address
              ? w("confirm")
              : w("book"),
        "tick",
      ) + pageBtn("edit", w("change"), "edit")
    );
  if (k === "cod" || k === "upi")
    return (
      quick("Pay online", w("pay"), "wallet") +
      quick("Reschedule with COD", w("cod"), "date") +
      pageBtn("options", "Other options", "chat")
    );
  if (k === "want" || k === "family")
    return (
      quick("Deliver again", w("retry"), "parcel") +
      quick("Return shipment", w("back"), "back") +
      (k === "want"
        ? quick("I never ordered this", w("unknown"))
        : quick("Let me check", "I’ll check with family"))
    );
  if (["addr", "pin", "land"].includes(k))
    return (
      pageBtn("address", w("address"), "pin") +
      quick("My address is correct", "My address is correct", "tick") +
      quick("Report issue", w("report"))
    );
  const d = p.date || data.dates.find((day) => day !== data.today);
  if (!d) return calendar;
  const picks = p.slot
    ? data.dates
        .filter((day) => day !== data.today)
        .slice(0, 2)
        .map((day) => [day, p.slot])
    : (k === "slot" ? ranges : ["morning", "evening"]).map((slot) => [d, slot]);
  return (
    picks
      .map(([day, slot]) =>
        quick(
          day + " " + slot,
          dateLabel(day) + " · " + w(slot),
          slot === "evening" ? "moon" : "sun",
        ),
      )
      .join("") + calendar
  );
}
function pinned() {
  const p = c.plan;
  const title =
    c.status === "Resolved"
      ? "Confirmed"
      : c.status === "Muted"
        ? "Opted out"
        : c.status === "Human"
          ? "Support"
          : c.confirm
            ? "Review"
            : "Draft";
  $("pinned").innerHTML =
    Object.keys(p).length && c.status !== "Muted"
      ? '<button data-action="expand" aria-expanded="' +
        expanded +
        '">' +
        icon("parcel") +
        "<b>Delivery plan</b><span>" +
        title +
        "</span>" +
        icon("down") +
        "</button>" +
        (expanded
          ? planCard() +
            (c.status === "Open" ? pageBtn("edit", w("change"), "edit") : "")
          : "")
      : "";
}
function phoneUI() {
  renderVoice();
  hideSheet();
  $("top").innerHTML =
    '<button data-action="back" aria-label="Back to ops">' +
    icon("back") +
    "</button><i>»</i><div><b>Dellivery</b><small>" +
    (c.owner ? "Delivery support" : "AI delivery assistant") +
    '</small></div><button data-action="menu" aria-label="Support menu">' +
    icon("dots") +
    "</button>";
  pinned();
  const events = c.events.filter((e) => e.role !== "system");
  const order =
    '<div class="order"><div class="parcel">' +
    icon("parcel") +
    "</div><div><b>" +
    esc(c.brand) +
    "</b><small>Tracking ••••" +
    esc(c.awb.slice(-4)) +
    " · " +
    esc(c.address.city) +
    '</small></div><div class="amount"><b>₹' +
    Number(c.amount).toLocaleString("en-IN") +
    "</b><small>" +
    esc(c.payment) +
    "</small></div></div>";
  const last = events.at(-1),
    buttons = replies(last?.phrase);
  let stamp = "";
  thread.innerHTML =
    events
      .map((e, i) => {
        const outgoing = e.role === "customer",
          first = i === 0;
        const date = new Date(e.at * 1000).toLocaleDateString("en-IN", {
          day: "numeric",
          month: "short",
          year: "numeric",
        });
        const sep =
          date !== stamp ? '<div class="chip">' + date + "</div>" : "";
        stamp = date;
        const rich = first || (e === last && buttons);
        const text = first
          ? e.text.split("\n").slice(1).join("\n") || e.text
          : e.text;
        const review =
          e === last && ["review", "done"].includes(e.phrase) && c.summary;
        const slot =
          outgoing &&
          e.text.match(/^(20\d\d-\d\d-\d\d) (morning|afternoon|evening)$/);
        const body = slot
          ? esc(dateLabel(slot[1]) + " · " + w(slot[2]))
          : review
            ? esc(text.split(/\n| · /)[0]) +
              '<div class="receipt">' +
              planCard() +
              "</div>"
            : esc(text);
        return (
          sep +
          '<div class="wa ' +
          (outgoing ? "out" : "in") +
          (rich ? " rich" : "") +
          '">' +
          (first ? order : "") +
          '<div class="copy">' +
          body +
          "<time>" +
          time(e.at) +
          (outgoing ? " <strong>✓✓</strong>" : "") +
          "</time></div>" +
          (e === last && buttons
            ? '<div class="replylist">' + buttons + "</div>"
            : "") +
          "</div>" +
          (first
            ? '<div class="safe">' +
              icon("secure") +
              " Never share an OTP or UPI PIN in chat.</div>"
            : "")
        );
      })
      .join("") +
    (c.status === "Review"
      ? '<div class="chip">Waiting for support</div>'
      : "");
  form.hidden = c.status === "Muted";
  form.querySelector("button").innerHTML = icon("send");
  form.querySelector("button").setAttribute("aria-label", "Send");
  thread.scrollTop = thread.scrollHeight;
}
function calendar(day) {
  selectedDay =
    day ||
    (data.dates.includes(c.plan.date) && c.plan.date) ||
    data.dates.find((d) => d !== data.today) ||
    data.today;
  panel(
    w("date"),
    '<div class="days">' +
      data.dates
        .map(
          (d) =>
            '<button data-action="day" data-value="' +
            d +
            '" aria-pressed="' +
            (d === selectedDay) +
            '">' +
            dateLabel(d) +
            "</button>",
        )
        .join("") +
      "</div>" +
      ranges
        .map((slot) =>
          quick(
            selectedDay + " " + slot,
            w(slot),
            slot === "evening" ? "moon" : "sun",
          ),
        )
        .join("") +
      "<small>India time · Exact arrival times may vary.</small>",
  );
}
function addressForm() {
  const a = c.plan.address || c.address;
  panel(
    w("address"),
    '<form id="repair">' +
      [
        ["line1", "House number & street"],
        ["landmark", "Nearby landmark"],
        ["pincode", "Pincode · " + a.city],
      ]
        .map(
          ([k, l]) =>
            "<label>" +
            esc(l) +
            '<input required name="' +
            k +
            '" maxlength="140" ' +
            (k === "pincode"
              ? 'inputmode="numeric" pattern="[1-9][0-9]{5}"'
              : "") +
            ' value="' +
            esc(a[k]) +
            '"></label>',
        )
        .join("") +
      "<button>Review address</button></form>",
  );
  $("repair").onsubmit = (e) => {
    e.preventDefault();
    submitChat(
      "address",
      undefined,
      Object.fromEntries(new FormData(e.target)),
    );
  };
}
async function fresh(journey) {
  if (busy || group.length) return;
  if (phone.open) phone.close();
  const res = await fetch("/api/demo", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ journey: journey === "voice" ? "late" : journey }),
  });
  if (!res.ok) return notify("Demo unavailable");
  resetFilters();
  view = "My workspace";
  document.body.classList.add("reading");
  id = (await res.json()).id;
  history.replaceState(null, "", "?case=" + id);
  currentChat = id;
  entry.value = "";
  expanded = false;
  display = "";
  await refresh();
  if (!phone.open) openPhone();
  if (journey === "voice") voiceConsent();
}
function options() {
  panel(
    "Delivery options",
    pageBtn("calendar", w("date"), "date") +
      pageBtn("address", w("address"), "pin") +
      quick("Pay online", w("pay"), "wallet") +
      quick("Keep COD", "Keep cash on delivery", "wallet") +
      (c.plan.date ? quick("Call before arrival", "Call before arrival") : "") +
      quick("Return shipment", w("back"), "back"),
  );
}
function menu() {
  panel(
    "Support & settings",
    (c.status === "Muted"
      ? ""
      : pageBtn("language", "Change language", "chat") +
        quick("Human support", w("help")) +
        quick("Report issue", w("report")) +
        quick("STOP", "Stop messages", "close")) +
      (!data.live ? pageBtn("demo", "Try a fresh demo", "parcel") : ""),
  );
}
function demo() {
  panel(
    "Start a new demo",
    Object.entries(reasons)
      .map(([key, v], i) =>
        quick(
          ["late", "addr", "cod", "want", "future"][i],
          v,
          "parcel",
          "fresh",
        ),
      )
      .join(""),
  );
}
async function submitChat(op, text, fields) {
  if (busy) return;
  hideSheet();
  $("feedback").textContent = "Sending…";
  phone.setAttribute("aria-busy", "true");
  await act(op, text, fields);
  phone.removeAttribute("aria-busy");
  if ($("feedback").textContent === "Sending…") $("feedback").textContent = "";
}
phone.onclick = (e) => {
  const b = e.target.closest("button[data-action]");
  if (!b || busy) return;
  const { action, value } = b.dataset;
  if (group.length && value !== "STOP") return;
  if (action === "send") {
    clearTimeout(timer);
    group = [];
    return submitChat("customer", value);
  }
  const actions = {
    back: () => phone.close(),
    menu,
    hide: hideSheet,
    calendar: () => calendar(),
    day: () => calendar(value),
    options,
    edit: options,
    address: addressForm,
    expand: () => {
      expanded = !expanded;
      pinned();
    },
    demo,
    fresh: () => fresh(value),
    language: () =>
      panel(
        "Language",
        ["English", "Hinglish", "हिन्दी", "தமிழ்", "తెలుగు", "Telugu-English"]
          .map((v, i) => quick(["en", "hinglish", "hi", "ta", "te", "tenglish"][i], v))
          .join(""),
      ),
  };
  actions[action]?.();
};
phone.onclose = () => {
  silenceVoice();
  hideSheet();
  if (!group.length) $("feedback").textContent = "";
};
phone.oncancel = (e) => {
  if (!sheet.hidden) {
    e.preventDefault();
    hideSheet();
  }
};
form.onsubmit = (e) => {
  e.preventDefault();
  const text = entry.value.trim();
  if (!text || busy || id !== c?.id) return;
  clearTimeout(timer);
  entry.value = "";
  if (/^stop\b/i.test(text)) {
    group = [];
    return submitChat("customer", text);
  }
  group.push(text);
  $("feedback").textContent = group.join(" · ");
  timer = setTimeout(() => {
    const value = group.join(" ");
    group = [];
    submitChat("customer", value);
  }, 1100);
};
async function initChat() {
  const params = new URLSearchParams(location.search);
  await refresh();
  if (!data) return;
  if (
    !data.live &&
    ["late", "addr", "cod", "want", "future", "voice"].includes(
      params.get("try"),
    )
  )
    await fresh(params.get("try"));
  else if (data.rows.some((r) => r.id === params.get("case"))) {
    view = "All shipments";
    id = params.get("case");
    await refresh();
    openPhone();
  }
}
initChat();
setInterval(refresh, 4000);
