// System-Prompt für den Chat mit den Unterlagen bearbeiten
import { api } from "../api.js";
import { textEditor } from "./editor.js";

export const { init: initChatPrompt, renderState: renderChatPromptState } = textEditor("chat", "chat-prompt", "chatPrompt", api.saveChatPrompt,
  "Gespeichert. Gilt ab der nächsten Frage.");
