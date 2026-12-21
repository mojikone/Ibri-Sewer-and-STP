const fs = require("node:fs");
const path = require("node:path");
const { createRequire } = require("node:module");

const [sender, ...files] = process.argv.slice(2);
const mimeTypes = { ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
  ".png": "image/png",
  ".pdf": "application/pdf",
  ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
};
const linkedRequire = createRequire(sender);
const baileys = linkedRequire("@whiskeysockets/baileys");
const logger = linkedRequire("pino")({ level: "silent" });
const print = console.log;
console.log = (...values) => {
  if (values.every((value) => typeof value !== "object")) print(...values);
};

async function main() {
  if (files.length === 0 || files.some((file) => !fs.existsSync(file) || !Object.hasOwn(mimeTypes, path.extname(file).toLowerCase()))) {
    throw new Error("Supply existing PNG, PDF, or Word files.");
  }
  const { state, saveCreds } = await baileys.useMultiFileAuthState(path.join(path.dirname(sender), "auth"));
  if (!state.creds.registered) throw new Error("The saved WhatsApp device is unlinked.");
  let version;
  for (const fetchVersion of [baileys.fetchLatestWaWebVersion, baileys.fetchLatestBaileysVersion]) {
    if (!fetchVersion) continue;
    const result = await fetchVersion().catch(() => null);
    if (result?.version) {
      version = result.version;
      break;
    }
  }
  const socket = (baileys.default || baileys.makeWASocket)({
    auth: state, logger, ...(version ? { version } : {}),
    browser: baileys.Browsers.windows("Chrome"), markOnlineOnConnect: false,
  });
  socket.ev.on("creds.update", saveCreds);
  const acknowledged = new Set();
  socket.ev.on("messages.update", (updates) => {
    for (const entry of updates) {
      if (entry.key.fromMe && (entry.update.status ?? 0) >= 2) acknowledged.add(entry.key.id);
    }
  });
  await new Promise((resolve, reject) => {
    const timeout = setTimeout(() => reject(new Error("The WhatsApp link did not open.")), 30000);
    socket.ev.on("connection.update", ({ connection }) => {
      if (connection === "open") {
        clearTimeout(timeout);
        resolve();
      } else if (connection === "close") {
        clearTimeout(timeout);
        reject(new Error("The WhatsApp link closed before it opened."));
      }
    });
  });
  const self = baileys.jidNormalizedUser(socket.user.id);
  const sent = [];
  for (const file of files) {
    const name = path.basename(file);
    const message = await socket.sendMessage(self, {
      document: { url: file }, mimetype: mimeTypes[path.extname(file).toLowerCase()], fileName: name,
    });
    sent.push({ id: message.key.id, name });
    print("Uploaded and sent", name);
  }
  await baileys.delay(3500);
  print("Acknowledged", sent.filter(({ id }) => acknowledged.has(id)).length, "of", sent.length);
}

main().then(() => process.exit(0), () => {
  console.error("WhatsApp sending stopped before the batch completed.");
  process.exit(1);
});

