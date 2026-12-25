const $ = (id) => document.getElementById(id),
  esc = (s) =>
    String(s ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
const reasons = {
  CUSTOMER_NOT_REACHABLE: "Customer unreachable",
  ADDRESS_ISSUE: "Address issue",
  COD_NOT_READY: "COD not ready",
  CUSTOMER_REFUSED: "Customer refused",
  FUTURE_DELIVERY_REQUESTED: "Future delivery",
};
const time = (t) =>
    new Date(t * 1000).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    }),
  age = (t) => Math.max(0, Math.floor((Date.now() / 1000 - t) / 60)) + "m";
const badge = (r) =>
    '<span class="tag ' + r.status + '">' + r.status + "</span>",
  row = (l, r) => '<div class="row"><span>' + l + "</span>" + r + "</div>";
let data,
  c,
  id,
  view = "My workspace",
  tab = "Conversation",
  busy = false,
  display = "",
  shown = [],
  timer,
  group = [];
const who = () => $("who").value;
const notify = (t) => {
  $("toast").textContent = t;
  $("toast").hidden = false;
  setTimeout(() => ($("toast").hidden = true), 3500);
};
async function api(path, body) {
  const r = await fetch(
    "/api/cases" + path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  if (!r.ok)
    throw Error(
      r.status === 409
        ? "Case changed or action unavailable. Refreshing."
        : "Could not complete request. Check connection.",
    );
  return r.json();
}
function choose(key) {
  if (busy || group.length) return;
  id = key;
  tab = "Conversation";
  display = "";
  refresh();
}
function nav(v) {
  view = v;
  $("filter").selectedIndex = 0;
  render();
}
function render() {
  const lead = view === "Team lead",
    rows = data.rows,
    mine = rows.filter((r) => !r.owner || r.owner === who()),
    list = view === "My workspace" ? mine : rows;
  const needs = list.filter((r) => ["Review", "Human"].includes(r.status)),
    done = rows.filter((r) => r.status === "Resolved"),
    rescued = done.filter((r) => r.outcome !== "rto");
  $("nav").innerHTML = ["My workspace", "All shipments", "Team lead"]
    .map(
      (x) =>
        '<button class="' +
        (x === view ? "active" : "") +
        '" onclick="nav(this.textContent)">' +
        x +
        "</button>",
    )
    .join("");
  $("mode").textContent = data.live ? "Sandbox connected" : "Local simulation";
  $("title").innerHTML =
    "<div><h1>" +
    (lead ? "Team overview" : view === "My workspace" ? "Work queue" : view) +
    "</h1><small>" +
    (lead
      ? "Workload and shipment outcomes across the desk"
      : esc(who()) +
        " · " +
        needs.length +
        " cases need attention · updated " +
        time(Date.now() / 1000)) +
    "</small></div>" +
    (lead
      ? '<button class="primary" onclick="nav(\'All shipments\')">View shipments →</button>'
      : '<button class="primary" onclick="nextCase()">Next recommended →</button>');
  const metrics = lead
    ? [
        ["Contacted", rows.length, "Sent"],
        ["Needs attention", needs.length, "Queue"],
        [
          "Rescued*",
          Math.round((rescued.length * 100) / (rows.length || 1)) + "%",
          "Actions",
        ],
        ["Median resolution", data.median + "s", done.length + " resolved"],
      ]
    : [
        ["Needs attention", needs.length, "Queue"],
        [
          "High priority",
          needs.filter((r) => r.priority === 0).length,
          "Urgent",
        ],
        [
          "Assigned to me",
          rows.filter((r) => r.owner === who()).length,
          "Mine",
        ],
        [
          "AI handling",
          rows.filter((r) => r.status === "Open").length,
          "Active",
        ],
      ];
  $("metrics").innerHTML = metrics
    .map(
      ([k, n, s]) =>
        '<div class="card"><small>' +
        k +
        "</small>" +
        row("<strong>" + n + "</strong>", "<em>" + s + "</em>") +
        "</div>",
    )
    .join("");
  $("workspace").style.display = lead ? "none" : "";
  $("filters").style.display = lead ? "none" : "";
  $("lead").style.display = lead ? "" : "none";
  if (lead) {
    const bars = (keys, lookup) =>
      keys
        .map((k) => {
          let n = lookup(k);
          return row(
            k,
            '<progress max="' +
              (rows.length || 1) +
              '" value="' +
              n +
              '"></progress><b>' +
              n +
              "</b>",
          );
        })
        .join("");
    $("lead").innerHTML =
      "<div><h2>Failure reasons</h2>" +
      bars(
        Object.values(reasons),
        (k) => rows.filter((r) => reasons[r.reason] === k).length,
      ) +
      "</div><div><h2>Case ownership</h2>" +
      bars(
        ["Unassigned", "Aisha", "Kavya", "Rohit", "Fatima"],
        (k) => needs.filter((r) => (r.owner || "Unassigned") === k).length,
      ) +
      "</div><div><h2>Needs attention</h2>" +
      needs
        .slice(0, 10)
        .map((r) =>
          row(
            esc(r.issue),
            "<button onclick=\"nav('All shipments');choose('" +
              r.id +
              "')\">" +
              esc(r.awb) +
              " →</button>",
          ),
        )
        .join("") +
      "</div><div><h2>Confirmed outcomes</h2>" +
      bars(
        ["reattempt", "address", "payment-mode", "rto"],
        (k) => done.filter((r) => r.outcome.includes(k)).length,
      ) +
      "<small>* Rescued is a proxy. " +
      rescued.length +
      " of " +
      rows.length +
      " shipments have confirmed non-return actions. Final delivery is unverified. Contacted counts chat openings. Simulation data is illustrative.</small></div>";
    return;
  }
  const filter = $("filter").value;
  shown = list.filter(
    (r) =>
      (!$("language").selectedIndex || r.lang === $("language").value) &&
      (!$("reason").selectedIndex || r.reason === $("reason").value) &&
      (!r.owner || view !== "My workspace" || r.owner === who()) &&
      (filter === "All cases" ||
        r.status === filter ||
        (filter === "My cases" && r.owner === who()) ||
        (filter === "Disputes" && r.dispute)) &&
      (r.awb + " " + r.brand)
        .toLowerCase()
        .includes($("q").value.toLowerCase()),
  );
  $("queue").innerHTML =
    '<div class="sticky label">Priority order · ' +
    shown.length +
    " cases</div>" +
    shown
      .map(
        (r) =>
          '<button class="' +
          (id === r.id ? "selected" : "") +
          '" onclick="choose(\'' +
          r.id +
          "')\">" +
          row("<b>" + esc(r.brand) + "</b>", badge(r)) +
          '<span class="' +
          (r.priority === 0 ? "urgent" : "") +
          '">' +
          esc(r.issue || reasons[r.reason]) +
          "</span>" +
          row(
            "<small>" + esc(r.awb) + " · " + r.lang.toUpperCase() + "</small>",
            "<small>" + age(r.last) + "</small>",
          ) +
          "</button>",
      )
      .join("");
}
function nextCase() {
  const r =
    shown.find((r) => r.id !== id && r.priority < 2 && !r.owner) ||
    shown.find((r) => r.id !== id && r.priority < 4);
  if (r) choose(r.id);
  else notify("No other active cases in this view");
}
function bubbles(customer = false) {
  return c.events
    .filter((e) => e.role !== "system" || (!customer && tab === "Timeline"))
    .map((e) =>
      e.role === "system"
        ? '<div class="system">' + time(e.at) + " · " + esc(e.text) + "</div>"
        : '<div class="' +
          (e.role === "customer" ? "by" : "") +
          '"><small>' +
          {
            agent: "Dellivery AI",
            operator: "Delivery support",
            customer: customer ? "You" : "Customer",
          }[e.role] +
          " · " +
          time(e.at) +
          '</small></div><div class="bubble ' +
          e.role +
          '">' +
          esc(e.text) +
          "</div>",
    )
    .join("");
}
function plan() {
  const a = c.plan.address;
  return c.summary
    ? '<div class="plan"><b>' +
        (c.status === "Resolved"
          ? "Confirmed action"
          : c.confirm
            ? "Review delivery plan"
            : "Delivery draft") +
        "</b>" +
        esc(c.summary) +
        (a
          ? Object.keys(a)
              .filter((k) => a[k] !== c.address[k])
              .map(
                (k) =>
                  "<div><s>" +
                  esc(c.address[k] || "Missing") +
                  '</s> → <b style="display:inline">' +
                  esc(a[k]) +
                  "</b></div>",
              )
              .join("")
          : "") +
        "</div>"
    : "";
}
function detail() {
  const mine = c.owner === who(),
    active = ["Open", "Review"].includes(c.status);
  $("chat").innerHTML =
    '<div class="pad">' +
    row(
      "<div><h2>" +
        esc(c.brand) +
        "</h2><small>" +
        esc(c.awb) +
        " · " +
        c.lang.toUpperCase() +
        " · " +
        (c.owner || "Unassigned") +
        "</small></div>",
      '<button onclick="openPhone()">Customer chat ↗</button>',
    ) +
    '<div class="tabs">' +
    ["Conversation", "Timeline"]
      .map(
        (t) =>
          '<button class="' +
          (t === tab ? "active" : "") +
          '" onclick="tab=this.textContent;detail()">' +
          t +
          "</button>",
      )
      .join("") +
    '</div></div><div class="history">' +
    bubbles() +
    '</div><div class="composer">' +
    (mine
      ? '<small>Automation paused · You have control</small><textarea id="draft" placeholder="Write a reply or internal note"></textarea>' +
        row(
          "<button onclick=\"act('note',draft.value)\">Internal note</button>",
          '<button onclick="act(\'resume\')">Resume AI</button><button class="primary" onclick="act(\'reply\',draft.value)">Send</button>',
        )
      : active
        ? '<button class="primary wide" onclick="act(\'claim\')">Take over conversation</button>'
        : "<small>" +
          esc(
            c.owner ? "Read only · " + c.owner : "Case status · " + c.status,
          ) +
          "</small>") +
    "</div>";
  if (mine) {
    const actions = document.createElement("div");
    actions.className = "tabs";
    actions.innerHTML =
      '<button onclick="translation(true)">Translate customer</button><button onclick="translation(false)">Translate draft</button><button onclick="act(\'resolve\')">Close case</button><div id="translation"></div>';
    document.querySelector(".composer").append(actions);
  }
  const h = document.querySelector(".history");
  h.scrollTop = h.scrollHeight;
  $("context").innerHTML =
    '<div class="copilot"><h3>✦ Private copilot</h3><p>' +
    esc(c.issue || reasons[c.reason]) +
    ". " +
    esc(c.outcome || "No completed action") +
    '.</p><div class="label">Suggested reply · ' +
    c.lang.toUpperCase() +
    "</div><p>" +
    esc(c.copilot.draft) +
    "</p><details><summary>English & translated replies</summary><p>" +
    esc(c.copilot.meaning) +
    "</p>" +
    c.copilot.phrases
      .map(
        (p, i) =>
          "<p>" +
          esc(p.en) +
          "<br>" +
          esc(p.local) +
          (mine
            ? ' <button onclick="draft.value=c.copilot.phrases[' +
              i +
              '].local">Use</button>'
            : "") +
          "</p>",
      )
      .join("") +
    "</details>" +
    (mine
      ? '<button onclick="draft.value=c.copilot.draft">Insert draft</button>'
      : "") +
    '</div><section><div class="label">Shipment details</div>' +
    row("Reason", esc(reasons[c.reason])) +
    row("Attempt", c.attempt) +
    row("Amount", "₹" + c.amount) +
    row("City", esc(c.address.city)) +
    row("Status", badge(c)) +
    "</section><section>" +
    plan() +
    "<small>" +
    esc(c.dispute ? "Customer dispute recorded · unverified" : "") +
    "</small></section>";
  if ($("phone").open) phoneUI();
}
async function refresh(force = false) {
  if (busy && !force) return;
  try {
    data = await api("");
    if (!id) id = data.rows[0]?.id;
    render();
    if (!id) return;
    const key = id,
      newcase = await api("/" + key);
    if (id !== key) return;
    const stamp = JSON.stringify([
      newcase.events.length,
      newcase.rev,
      newcase.status,
      key,
      who(),
    ]);
    if (display !== stamp) {
      const prev = c?.id === key ? $("draft")?.value : "";
      c = newcase;
      display = stamp;
      detail();
      if (prev && $("draft")) $("draft").value = prev;
    }
  } catch (e) {
    notify(e.message);
  }
}
async function act(op, text) {
  if (c?.id !== id || busy || (text !== undefined && !text.trim())) return;
  busy = true;
  try {
    await api("/" + id, { op, text, rev: c.rev, user: who() });
    if ($("draft") && op !== "customer") $("draft").value = "";
    await refresh(true);
  } catch (e) {
    notify(e.message);
    await refresh(true);
  } finally {
    busy = false;
  }
}
function openPhone() {
  $("phone").showModal();
  phoneUI();
}
const btn = (text, label = text) =>
  '<button data-msg="' + esc(text) + '">' + esc(label) + "</button>";
function phoneUI() {
  $("top").innerHTML = row(
    "<div><b>Dellivery</b><br><small>" +
      (c.owner ? "Delivery support" : "AI delivery assistant") +
      "</small></div>",
    '<button onclick="menu()">☰</button><button onclick="document.getElementById(\'phone\').close()">✕</button>',
  );
  $("thread").innerHTML =
    '<div class="bubble"><b>▣ ' +
    esc(c.brand) +
    "</b> · ••••" +
    esc(c.awb.slice(-4)) +
    "<br>₹" +
    c.amount +
    " · " +
    esc(c.address.city) +
    "</div>" +
    bubbles(true) +
    plan();
  $("thread").scrollTop = $("thread").scrollHeight;
  const k = c.events.at(-1)?.phrase;
  $("choices").innerHTML =
    c.status !== "Open"
      ? ""
      : c.confirm
        ? btn(
            "Confirm changes",
            { hi: "पुष्टि करें", ta: "உறுதிப்படுத்தவும்", hinglish: "Confirm karein" }[
              c.lang
            ] || "Confirm changes",
          ) +
          btn("Edit") +
          (c.plan.date ? btn("Call before arrival") : "")
        : k === "cod" || k === "upi"
          ? btn("Pay online") + btn("Reschedule with COD")
          : k === "want" || k === "family"
            ? btn("Deliver again") +
              btn("Return shipment") +
              btn("I never ordered this")
            : ["addr", "land", "pin"].includes(k)
              ? btn("My address is correct") + btn("Report issue")
              : "";
  if (
    c.status === "Open" &&
    !c.confirm &&
    ["late", "future", "invalid", "day", "slot"].includes(k)
  ) {
    const preferred = c.plan.date || data.dates.find((d) => d !== data.today);
    const slots = c.plan.slot
      ? [c.plan.slot]
      : ["morning", "afternoon", "evening"];
    if (preferred)
      $("choices").innerHTML += slots
        .map((slot) =>
          btn(preferred + " " + slot, preferred.slice(5) + " · " + slot),
        )
        .join("");
  }
  if (c.status === "Open")
    $("choices").innerHTML +=
      '<button onclick="schedule()">Choose date & time</button>';
  $("message").style.display = c.status === "Muted" ? "none" : "";
}
function schedule() {
  $("choices").innerHTML = data.dates
    .flatMap((date) =>
      ["morning", "afternoon", "evening"].map((slot) =>
        btn(date + " " + slot, date.slice(5) + " · " + slot),
      ),
    )
    .join("");
}
function menu() {
  if (c.status === "Muted") return;
  $("choices").innerHTML = [
    "en",
    "hi",
    "hinglish",
    "ta",
    "Report issue",
    "Human support",
    "STOP",
  ]
    .map((v) => btn(v))
    .join("");
}
$("choices").onclick = (e) => {
  if (e.target.dataset.msg) {
    clearTimeout(timer);
    const value = e.target.dataset.msg;
    const combined =
      group.length && value !== "STOP" ? group.join(" ") + " " + value : value;
    group = [];
    act("customer", combined);
  }
};
$("message").onsubmit = (e) => {
  e.preventDefault();
  const input = e.target.elements[0],
    v = input.value.trim();
  if (!v || busy) return;
  input.value = "";
  clearTimeout(timer);
  if (/^stop\b/i.test(v)) {
    group = [];
    act("customer", v);
    return;
  }
  group.push(v);
  timer = setTimeout(() => {
    act("customer", group.join(" "));
    group = [];
  }, 1100);
};
$("reason").innerHTML += Object.entries(reasons)
  .map(([v, t]) => '<option value="' + v + '">' + t + "</option>")
  .join("");
$("filters").oninput = () => {
  render();
  if (shown.length && !shown.some((x) => x.id === id)) choose(shown[0].id);
};
$("who").onchange = () => {
  view = who() === "Fatima" ? "Team lead" : "My workspace";
  refresh();
};
refresh();
setInterval(refresh, 4000);

async function translation(incoming) {
  const target = $("translation"),
    draft = $("draft");
  if (!incoming && !draft.value.trim()) return;
  target.textContent = "Translating…";
  const res = await fetch("/api/translate/" + id, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ incoming, text: draft.value }),
  });
  const d = await res.json();
  if (d.unavailable || incoming) target.textContent = d.text;
  else {
    draft.value = d.text;
    target.textContent = "Review before sending";
  }
}
