import { SupportChat } from "./support-chat.js";

const reply = await new SupportChat().send(
  "Show Riley the latest status for order ORD-123 and the next step.",
);
console.log(JSON.stringify(reply, null, 2));
