const voiceBox = $("voice"),
  promptAudio = new Audio("/static/voice.mp3");
let callTone, ringTimer, playingCall;
function silenceVoice() {
  clearInterval(ringTimer);
  promptAudio.pause();
  promptAudio.currentTime = 0;
  playingCall = null;
}
function chime() {
  if (!callTone || callTone.state !== "running") return;
  for (let i = 0; i < 2; i++) {
    const osc = callTone.createOscillator(),
      g = callTone.createGain(),
      t = callTone.currentTime + i * 0.28;
    osc.frequency.value = 480;
    osc.connect(g).connect(callTone.destination);
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(0.09, t + 0.025);
    g.gain.linearRampToValueAtTime(0, t + 0.22);
    osc.start(t);
    osc.stop(t + 0.23);
  }
}
function vBtn(action, label) {
  return (
    '<button type="button" data-voice="' + action + '">' + label + "</button>"
  );
}
function voiceConsent() {
  voiceBox.hidden = false;
  voiceBox.className = "consent";
  voiceBox.innerHTML =
    "<b>Try a browser call</b><p>Keep this chat open without replying. You’ll get one reminder after 5 seconds and a call after 12 seconds. No phone number or microphone needed.</p>" +
    vBtn("demo", "Enable demo call") +
    vBtn("hide", "Maybe later");
}
function renderVoice() {
  const state = c.voice;
  if (playingCall !== id + state) silenceVoice();
  voiceBox.className = "";
  voiceBox.hidden = false;
  if (state === "waiting")
    voiceBox.innerHTML = vBtn("end", "Browser call enabled · Cancel");
  else if (c.can_voice)
    voiceBox.innerHTML = vBtn(
      "options",
      "Allow a browser call if I don’t reply",
    );
  else if (["ringing", "answered"].includes(state)) {
    const incoming = state === "ringing";
    voiceBox.className = "calling";
    voiceBox.innerHTML =
      '<small>DELLIVERY · BROWSER CALL</small><div class="voiceAvatar">☎</div><h2>' +
      (incoming ? "Incoming call" : "Delivery options") +
      "</h2><p>Automated delivery assistant</p>" +
      (incoming
        ? vBtn("answer", "Answer") + vBtn("end", "Decline")
        : vBtn("slot", "1　Choose a time in chat") +
          vBtn("support", "2　Human support") +
          vBtn("stop", "9　Stop messages") +
          vBtn("repeat", "Replay audio") +
          vBtn("end", "End call"));
    if (!playingCall) {
      playingCall = id + state;
      if (incoming) {
        chime();
        ringTimer = setInterval(chime, 2500);
      } else promptAudio.play().catch(() => {});
    }
  } else if (["missed", "ended", "declined", "disabled"].includes(state))
    voiceBox.textContent = "Browser call · " + state;
  else voiceBox.hidden = true;
}
voiceBox.onclick = async (e) => {
  const action = e.target.closest("button")?.dataset.voice;
  if (!action || busy || group.length) return;
  if (action === "options") {
    voiceBox.className = "consent";
    voiceBox.innerHTML =
      "<b>One automated browser call</b><p>Leave this chat open. If you don’t reply, we’ll remind you in one hour and call after 90 minutes.</p>" +
      vBtn("enable", "Allow one call") +
      (!data.live ? vBtn("demo", "Try 12-second demo") : "") +
      vBtn("hide", "Cancel");
    return;
  }
  if (action === "hide") return renderVoice();
  if (action === "repeat") {
    promptAudio.currentTime = 0;
    return promptAudio.play().catch(() => {});
  }
  if (["enable", "demo"].includes(action) && window.AudioContext) {
    callTone ??= new AudioContext();
    callTone.resume().catch(() => {});
  }
  silenceVoice();
  const target = id;
  await act("voice", action);
  if (
    target === id &&
    phone.open &&
    action === "slot" &&
    c.voice === null &&
    c.status === "Open"
  )
    calendar();
};
