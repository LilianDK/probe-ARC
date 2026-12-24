// Neustart der App überbrücken: Bei einem Update ist sie kurz nicht erreichbar, das Gateway davor antwortet dann selbst mit 502 oder 503.
const STEP = 3000;            // so oft wird nachgesehen, ob die App wieder da ist
const LIMIT = 5 * 60 * 1000;  // danach gilt sie als ausgefallen
const ATTEMPTS = 3;           // so oft wird ein Aufruf wiederholt, z. B. falls er selbst den Absturz auslöst

const pause = (ms) => new Promise((done) => { setTimeout(done, ms); });
const failure = (text) => Object.assign(new Error(text), { fatal: true });

/** Kommt die Antwort vom Gateway statt von der App? Deren eigene Fehler haben immer einen Text (detail). */
const isDown = (r, body) => (r.status === 502 || r.status === 503) && !body.detail;

async function isBack() {
  try { return (await fetch("healthz", { cache: "no-store", signal: AbortSignal.timeout(5000) })).status < 500; } catch { return false; }
}

async function poll() {
  const note = Object.assign(document.createElement("div"), { className: "notice warn restart-note", textContent: "probe-ARC startet neu, es geht gleich weiter …" });
  note.setAttribute("role", "status");
  document.body.append(note);
  try {
    for (const end = Date.now() + LIMIT; Date.now() < end;) {
      await pause(STEP);
      if (await isBack()) return true;
    }
    return false;
  } finally {
    note.remove();
  }
}

// Mehrere Aufrufe warten gemeinsam
let waiting = null;
const untilBack = () => (waiting ??= poll().finally(() => { waiting = null; }));

/** send() liefert {r, body}. Ist die App nicht erreichbar: warten und den Aufruf wiederholen. repeat false: nur melden, weil der Aufruf
    etwas neu anlegt oder eine spätere Eingabe überschreiben könnte. */
export async function withRestart(send, repeat) {
  for (let attempt = 0; ; attempt++) {
    const answer = await send();
    if (!isDown(answer.r, answer.body)) return answer;
    if (!repeat) throw failure("probe-ARC startet gerade neu. Bitte gleich noch einmal versuchen.");
    if (attempt === ATTEMPTS) throw failure(`probe-ARC ist bei diesem Schritt mehrmals ausgefallen (Fehler ${answer.r.status}).`);
    if (!await untilBack()) throw failure("probe-ARC ist seit fünf Minuten nicht erreichbar. Bitte später noch einmal versuchen.");
  }
}
