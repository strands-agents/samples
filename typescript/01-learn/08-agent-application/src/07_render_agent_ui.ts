import { SupportChat } from "./support-chat.js";

const chat = await SupportChat.create();
const reply = await chat.send(
  "Show Riley the latest status for order ORD-123 and the next step.",
);
console.log(JSON.stringify(reply, null, 2));
