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
      r.status === 422
        ? "Leave refund, discount and free delivery decisions to the brand."
        : r.status === 409
          ? "Case changed or action unavailable. Refreshing."
          : "Could not complete request. Check connection.",
    );
  return r.json();
}
const people = ["Aisha", "Kavya", "Rohit", "Fatima"];
const paths = {
  inbox: "M3 14l3-10h12l3 10v6H3zM3 14h6l1 3h4l1-3h6",
  box: "M3 7l9-5 9 5v10l-9 5-9-5zM3 7l9 5 9-5M12 12v10M8 5l9 5",
  chart: "M4 19V9M11 19V4M18 19v-7",
  urgent: "M12 3 2 21h20zM12 9v5m0 3v.2",
  me: "M8 8a4 4 0 1 1 8 0 4 4 0 1 1-8 0M4 21v-2q0-5 8-5t8 5v2",
  spark: "M10 4Q10 13 2 13Q10 13 10 22Q10 13 18 13Q10 13 10 4M19 2v6m-3-3h6",
  clock: "M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0M12 7v5l4 2",
  check: "M4 12l5 5L20 6",
  next: "M3 12h17m-6-6 6 6-6 6",
  lock: "M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3M12 14v3",
};
const glyph = (k) =>
  '<svg class="ico" aria-hidden="true" viewBox="0 0 24 24"><path d="' +
  paths[k] +
  '"/></svg>';
const languages = {
  en: "English",
  ta: "Tamil",
  te: "Telugu",
  tenglish: "Telugu-English",
  hi: "Hindi",
  hinglish: "Hinglish",
};
const titleOf = (r) =>
  r.issue === "Payment or recipient dispute"
    ? "Payment or recipient check"
    : r.issue || reasons[r.reason];
const initials = (r) =>
  '<i class="avatar color' +
  (r.brand.length % 5) +
  '">' +
  esc(r.brand.slice(0, 2).toUpperCase()) +
  "</i>";
const count = (list, fn) => list.filter(fn).length;
const attention = (r) => ["Review", "Human"].includes(r.status);
const since = (r) => {
  const min = Math.max(0, Math.floor((Date.now() / 1000 - r.last) / 60));
  return min >= 1440
    ? Math.floor(min / 1440) + "d"
    : min >= 60
      ? Math.floor(min / 60) + "h"
      : min + "m";
};
const go = (key, label) =>
  "<button onclick=\"choose('" + key + "')\">" + esc(label) + " ↗</button>";
const navItems = ["My workspace", "All shipments", "Team lead"];
let focus = "",
  userDrafts = {},
  editing = "reply";
function choose(key) {
  if (busy || group.length) return;
  saveDraft();
  id = key;
  tab = "Conversation";
  editing = "reply";
  display = "";
  document.body.classList.add("reading");
  refresh();
}
function saveDraft() {
  if ($("draft") && c?.owner)
    userDrafts[c.owner + c.id + editing] = $("draft").value;
}
function resetFilters() {
  focus = "";
  $("q").value = "";
  for (const el of $("filters").querySelectorAll("select"))
    el.selectedIndex = 0;
}
function nav(v) {
  if (busy || group.length) return;
  resetFilters();
  saveDraft();
  view = v;
  if (v === "Team lead" && !data.live) $("who").value = "Fatima";
  history.replaceState(
    null,
    "",
    v === "Team lead" ? "#lead" : location.pathname,
  );
  display = "";
  document.body.classList.remove("reading");
  render();
  refresh();
}
function scope(label) {
  focus = focus === label ? "" : label;
  applyFilters();
}
function applyFilters() {
  render();
  if (shown.length && !shown.some((r) => r.id === id)) choose(shown[0].id);
}
function render() {
  const lead = view === "Team lead",
    rows = data.rows;
  const list =
    view === "My workspace"
      ? rows.filter((r) => !r.owner || r.owner === who())
      : rows;
  const needs = list.filter(attention),
    done = rows.filter((r) => r.status === "Resolved");
  const recovered = count(done, (r) => r.outcome !== "rto");
  const urgent = (r) => attention(r) && r.priority === 0;
  const scopes = {
    "Needs attention": attention,
    "High priority": urgent,
    "Assigned to me": (r) => r.owner === who() && attention(r),
    "AI handling": (r) => r.status === "Open",
  };
  if ($("nav").dataset.view !== view) {
    $("nav").dataset.view = view;
    $("nav").innerHTML = navItems
      .map(
        (v, i) =>
          '<button class="' +
          (view === v ? "active" : "") +
          '" onclick="nav(navItems[' +
          i +
          '])">' +
          glyph(["inbox", "box", "chart"][i]) +
          v +
          "</button>",
      )
      .join("");
  }
  $("mode").textContent = data.live ? "Sandbox" : "Simulation";
  $("title").innerHTML =
    "<div><h1>" +
    (lead
      ? "Team overview"
      : view === "My workspace"
        ? who() + "’s work queue"
        : view) +
    '</h1><small><i class="live"></i>Live · ' +
    list.length +
    " shipments · Updated " +
    time(Date.now() / 1000) +
    '</small></div><div class="actions">' +
    (lead
      ? '<button onclick="nav(navItems[1])">View all shipments →</button>'
      : (data.live
          ? ""
          : "<button onclick=\"fresh('voice')\">Voice demo</button><button onclick=\"fresh('late')\">＋ New demo chat</button>") +
        '<button class="primary" onclick="nextCase()">Next recommended ' +
        glyph("next") +
        "</button>") +
    "</div>";
  const metrics = lead
    ? [
        ["Contacted", rows.length, "inbox", "Chat openings"],
        ["Resolved", done.length, "check", "Confirmed actions"],
        [
          "Recovery rate",
          Math.round((recovered * 100) / (rows.length || 1)) + "%",
          "chart",
          "Action proxy",
        ],
        [
          "Median resolution",
          data.median < 60
            ? data.median + "s"
            : Math.round(data.median / 60) + "m",
          "clock",
          "From chat opening",
        ],
      ]
    : Object.entries(scopes).map(([name, fn], i) => [
        name,
        count(list, fn),
        ["inbox", "urgent", "me", "spark"][i],
      ]);
  const tag = lead ? "div" : "button";
  $("metrics").innerHTML = metrics
    .map(
      ([name, value, ico, sub]) =>
        "<" +
        tag +
        ' class="metric ' +
        ico +
        (focus === name ? " chosen" : "") +
        '" ' +
        (lead ? "" : "onclick=\"scope('" + name + "')\"") +
        "><i>" +
        glyph(ico) +
        "</i><div>" +
        name +
        "<strong>" +
        value +
        "</strong></div>" +
        (sub ? "<small>" + sub + "</small>" : "") +
        "</" +
        tag +
        ">",
    )
    .join("");
  $("workspace").hidden = $("filters").hidden = lead;
  $("lead").hidden = !lead;
  $("impact").hidden = !lead;
  if (lead) {
    renderLead(rows, needs, done);
    return;
  }
  const filter = $("filter").value;
  shown = list.filter(
    (r) =>
      (!focus || scopes[focus](r)) &&
      (!$("language").selectedIndex || r.lang === $("language").value) &&
      (!$("reason").selectedIndex || r.reason === $("reason").value) &&
      (filter === "All cases" ||
        r.status === filter ||
        (filter === "My cases" && r.owner === who()) ||
        (filter === "Disputes" && r.dispute)) &&
      (r.awb + " " + r.brand)
        .toLowerCase()
        .includes($("q").value.trim().toLowerCase()),
  );
  const rank = (r) => r.priority * 2 + (r.owner === who() ? 0 : 1);
  shown.sort((a, b) => rank(a) - rank(b) || a.last - b.last);
  const queueHTML =
    '<div class="sticky">' +
    row("<b>Priority queue</b>", "<small>" + shown.length + " cases</small>") +
    "</div>" +
    shown
      .map(
        (r) =>
          '<button class="case ' +
          (id === r.id ? "selected" : "") +
          '" onclick="choose(\'' +
          r.id +
          "')\">" +
          initials(r) +
          "<div>" +
          row(
            "<b>" + esc(r.brand) + "</b>",
            "<small>" + since(r) + "</small>",
          ) +
          '<div class="reason ' +
          (urgent(r) ? "red" : "") +
          '">' +
          esc(titleOf(r)) +
          "</div>" +
          row("<small>" + esc(r.awb) + "</small>", badge(r)) +
          "</div></button>",
      )
      .join("");
  if ($("queue").innerHTML !== queueHTML) $("queue").innerHTML = queueHTML;
  $("workspace").classList.toggle("empty", !shown.length);
  $("clear").hidden =
    !focus &&
    !$("q").value &&
    !["filter", "reason", "language"].some((k) => $(k).selectedIndex);
}
function renderLead(rows, needs, done) {
  const available = people.slice(0, 3);
  const load = (name) => count(needs, (r) => r.owner === name);
  const recommended = available.slice().sort((a, b) => load(a) - load(b))[0];
  const pressure = needs.filter((r) => !r.owner);
  const bars = (items, total) =>
    items
      .map(
        ([k, n]) =>
          '<div class="bar">' +
          esc(k) +
          '<progress max="' +
          (total || 1) +
          '" value="' +
          n +
          '"></progress><b>' +
          n +
          "</b></div>",
      )
      .join("");
  const overview =
    '<section class="panel"><h2>Workload by owner</h2><p>' +
    pressure.length +
    " waiting for assignment · " +
    needs.length +
    " active support cases</p>" +
    bars(
      people.map((k) => [k, load(k)]),
      needs.length,
    ) +
    '</section><section class="panel"><h2>Failure mix</h2>' +
    bars(
      Object.values(reasons).map((k) => [
        k,
        count(rows, (r) => reasons[r.reason] === k),
      ]),
      rows.length,
    ) +
    "</section>";
  const body = needs
    .map(
      (r) =>
        "<tr><td><b>" +
        esc(r.brand) +
        "</b><small>" +
        esc(r.awb) +
        "</small></td><td>" +
        esc(titleOf(r)) +
        (r.dispute ? " · Disputed" : "") +
        "</td><td>" +
        since(r) +
        "</td><td>" +
        esc(r.owner || "Unassigned") +
        '</td><td><select aria-label="Assign ' +
        esc(r.awb) +
        '" id="to' +
        r.id +
        '">' +
        people
          .filter((n) => n !== r.owner)
          .map(
            (n) =>
              "<option " +
              (n === recommended ? "selected" : "") +
              ">" +
              n +
              "</option>",
          )
          .join("") +
        "</select><button onclick=\"assign('" +
        r.id +
        "'," +
        r.rev +
        ')">' +
        (r.owner ? "Transfer" : "Assign") +
        "</button></td><td><button onclick=\"inspect('" +
        r.id +
        "')\">Open ↗</button></td></tr>",
    )
    .join("");
  const out =
    overview +
    '<section class="panel full"><h2>Intervention queue</h2><p>' +
    count(needs, (r) => r.priority === 0) +
    " high priority · Suggested owner for the next unassigned case <b>" +
    recommended +
    '</b> (fewest active cases). Assignments pause AI.</p><div class="tablewrap"><table><thead><tr><th>Shipment</th><th>Reason</th><th>Last activity</th><th>Owner</th><th>Assign as Fatima</th><th></th></tr></thead><tbody>' +
    body +
    '</tbody></table></div></section><small class="full">Recovery rate counts confirmed non-return actions per chat opened. Delivery completion and payment receipt are unverified.</small>';
  if (!$("lead").contains(document.activeElement)) {
    const selected = Array.from($("lead").querySelectorAll("select"))
      .filter((el) => el.dataset.picked)
      .map((el) => [el.id, el.value]);
    $("lead").innerHTML = out;
    for (const [k, v] of selected)
      if ($(k) && Array.from($(k).options).some((opt) => opt.value === v)) {
        $(k).value = v;
        $(k).dataset.picked = "1";
      }
  }
}
$("lead").onchange = (e) => (e.target.dataset.picked = "1");
function inspect(key) {
  nav("All shipments");
  choose(key);
}
async function assign(key, rev) {
  const target = $("to" + key).value;
  if (who() !== "Fatima") {
    notify("Select Fatima in the demo role menu to assign cases.");
    return;
  }
  try {
    await api("/" + key, { op: "assign", text: target, user: who(), rev });
    document.activeElement.blur();
    await refresh();
    notify("Assigned to " + target);
  } catch (e) {
    notify(e.message);
    document.activeElement.blur();
    refresh();
  }
}
function nextCase() {
  const r = shown.find(
    (r) => r.id !== id && r.priority < 4 && (!r.owner || r.owner === who()),
  );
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
function setMode(mode) {
  saveDraft();
  editing = mode;
  detail();
  $("draft")?.focus();
}
function usePhrase(i) {
  if (editing !== "reply") setMode("reply");
  $("draft").value = i < 0 ? c.copilot.draft : c.copilot.phrases[i].local;
  $("draft").focus();
}
function showEvidence() {
  tab = "Conversation";
  saveDraft();
  detail();
  const b = Array.from(document.querySelectorAll(".history .customer")).at(-1);
  if (b) {
    b.scrollIntoView({ block: "nearest" });
    b.classList.add("highlight");
  }
}
function detail() {
  const mine = c.owner === who() && c.status === "Human",
    active = ["Open", "Review"].includes(c.status);
  const note = editing === "note";
  const compose = mine
    ? '<div class="tabs"><button class="' +
      (!note ? "active" : "") +
      '" onclick="setMode(\'reply\')">Reply</button><button class="' +
      (note ? "active" : "") +
      '" onclick="setMode(\'note\')">Internal note</button><small>AI paused</small></div><textarea id="draft" maxlength="1600" placeholder="' +
      (note ? "Visible only to operations" : "Reply to the customer") +
      '"></textarea><div class="tools">' +
      (note
        ? ""
        : '<button onclick="translation(false)">Translate draft</button>' +
          (c.can_resume
            ? "<button onclick=\"act('resume')\">Resume AI</button>"
            : "") +
          (c.can_close
            ? "<button onclick=\"act('resolve')\">Close case</button>"
            : "")) +
      '<button class="primary" onclick="act(\'' +
      editing +
      "',draft.value)\">" +
      (note ? "Save note" : "Send") +
      '</button></div><div id="translation"></div>'
    : active
      ? '<button class="primary wide" onclick="act(\'claim\')">Take over conversation</button>'
      : "<small>" +
        esc(c.owner ? "Read only · " + c.owner : "Case status · " + c.status) +
        "</small>";
  $("chat").innerHTML =
    '<div class="pad"><button class="mobile" onclick="document.body.classList.remove(\'reading\')">← Queue</button>' +
    row(
      "<b>" + esc(c.brand) + "</b> " + badge(c),
      '<button onclick="openPhone()">Customer chat ↗</button>',
    ) +
    "<small>" +
    esc(c.awb) +
    " · " +
    languages[c.lang] +
    " · " +
    esc(c.owner || "Unassigned") +
    '</small><div class="tabs">' +
    ["Conversation", "Timeline"]
      .map(
        (t) =>
          '<button class="' +
          (t === tab ? "active" : "") +
          '" onclick="saveDraft();tab=this.textContent;detail()">' +
          t +
          "</button>",
      )
      .join("") +
    '</div></div><div class="history">' +
    bubbles() +
    '</div><div class="composer ' +
    (mine && note ? "note" : "") +
    '">' +
    compose +
    "</div>";
  if (mine) $("draft").value = userDrafts[who() + id + editing] || "";
  const h = document.querySelector(".history");
  h.scrollTop = h.scrollHeight;
  const cp = c.copilot,
    latest = c.events.filter((e) => e.role === "customer").at(-1);
  $("context").innerHTML =
    '<div class="copilot"><h2>' +
    glyph("spark") +
    " Private AI copilot " +
    glyph("lock") +
    "</h2><small>Only visible to operations</small><h3>Case summary</h3><p>" +
    esc(reasons[c.reason]) +
    " · " +
    (c.issue ? esc(c.issue) : esc(c.status)) +
    "</p>" +
    (latest
      ? '<button class="quote" onclick="showEvidence()">“' +
        esc(latest.text.slice(0, 145)) +
        "” ↗</button>"
      : "") +
    (mine
      ? '<button onclick="translation(true)">Translate customer</button>'
      : "") +
    "<h3>Next step</h3><p>" +
    esc(cp.advice) +
    "</p>" +
    (mine || active
      ? "<h3>Suggested reply · " +
        languages[c.lang] +
        '</h3><div class="suggestion">' +
        esc(cp.draft) +
        (mine
          ? '<button class="wide" onclick="usePhrase(-1)">Insert draft</button>'
          : "") +
        "</div><details><summary>Translated replies</summary>" +
        cp.phrases
          .map(
            (p, i) =>
              "<p>" +
              esc(p.en) +
              "<br>" +
              esc(p.local) +
              (mine
                ? ' <button onclick="usePhrase(' + i + ')">Use</button>'
                : "") +
              "</p>",
          )
          .join("") +
        "</details>"
      : "") +
    "</div><section><h2>Shipment details</h2>" +
    row("Attempt", c.attempt) +
    row("Amount", "₹" + c.amount) +
    row("City", esc(c.address.city)) +
    row("Action", esc(c.outcome || "Pending")) +
    plan() +
    (c.dispute ? "<small>Dispute recorded · unverified</small>" : "") +
    "</section>";
  if ($("phone").open) phoneUI();
}
async function refresh(force = false) {
  if (busy && !force) return;
  try {
    data = await api("");
    if (!id) id = data.rows[0]?.id;
    render();
    if (!id) return;
    if (
      view !== "Team lead" &&
      !phone.open &&
      shown.length &&
      !shown.some((row) => row.id === id)
    ) {
      saveDraft();
      id = shown[0].id;
      display = "";
      render();
    }
    const key = id,
      newcase = await api("/" + key);
    if (id !== key || (busy && !force)) return;
    const stamp = JSON.stringify([
      newcase.events.length,
      newcase.rev,
      newcase.status,
      key,
      who(),
    ]);
    if (display !== stamp) {
      if (c?.id === key) saveDraft();
      else editing = "reply";
      c = newcase;
      display = stamp;
      detail();
    }
  } catch (e) {
    if ($("phone").open) $("feedback").textContent = e.message;
    else notify(e.message);
  }
}
async function act(op, text, fields) {
  if (c?.id !== id || busy || (text !== undefined && !text.trim())) return;
  busy = true;
  try {
    await api("/" + id, { op, text, fields, rev: c.rev, user: who() });
    if (op === "claim") editing = "reply";
    if ($("draft") && ["note", "reply", "resolve", "resume"].includes(op)) {
      $("draft").value = "";
      delete userDrafts[who() + id + editing];
      if (op === "note") {
        tab = "Timeline";
        notify("Private note saved");
      }
    }
    await refresh(true);
  } catch (e) {
    if ($("phone").open) $("feedback").textContent = e.message;
    else notify(e.message);
    await refresh(true);
  } finally {
    busy = false;
  }
}
$("reason").innerHTML += Object.entries(reasons)
  .map(([v, t]) => '<option value="' + v + '">' + t + "</option>")
  .join("");
$("filters").oninput = applyFilters;
$("who").onchange = () => {
  nav(who() === "Fatima" ? "Team lead" : "My workspace");
  if (shown.length && !shown.some((r) => r.id === id)) choose(shown[0].id);
};
if (location.hash === "#lead") {
  view = "Team lead";
  $("who").value = "Fatima";
}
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
  if (!target.isConnected) return;
  if (d.unavailable || incoming) target.textContent = d.text;
  else {
    draft.value = d.text;
    target.textContent = "Review before sending";
  }
}

$("finance").onsubmit = async (e) => {
  e.preventDefault();
  const fmt = (n) =>
    n.toLocaleString("en-IN", { style: "currency", currency: "INR" });
  const r = await fetch("/api/impact", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      spend: $("spend").value,
      rescues: $("rescues").value,
    }),
  });
  if (!r.ok) {
    $("unit").textContent = "Please check your inputs.";
    return;
  }
  const d = await r.json();
  $("unit").textContent =
    (d.unit === null
      ? "Cost per rescue undefined"
      : fmt(d.unit) + " per rescue") +
    " · Estimated net savings " +
    fmt(d.net_low) +
    " to " +
    fmt(d.net_high);
};
