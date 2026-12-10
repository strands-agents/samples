import { formatUiAction, parseUiAction } from "./ui-actions.js";

const message = formatUiAction("create_support_case", {
  orderId: "ORD-123",
  reason: "The package has not moved since Monday.",
});
const action = parseUiAction(message);

console.log(message);
console.log(`validated action=${action.name} orderId=${action.values.orderId}`);
