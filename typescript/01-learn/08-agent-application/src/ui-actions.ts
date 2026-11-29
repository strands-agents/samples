const prefix = "[ui action] ";
const allowedActions = new Set(["request_support", "create_support_case"]);

export interface UiAction {
  name: string;
  values: Record<string, string>;
}

function validateName(name: string): void {
  if (!name || /\s/.test(name)) {
    throw new Error("UI action names must be non-empty and contain no spaces.");
  }
  if (!allowedActions.has(name)) {
    throw new Error(`Unsupported UI action: ${name}.`);
  }
}

export function formatUiAction(name: string, values: Record<string, string>): string {
  validateName(name);
  return `${prefix}${name} ${JSON.stringify(values)}`;
}

export function parseUiAction(message: string): UiAction {
  if (!message.startsWith(prefix)) {
    throw new Error("The message is not a UI action.");
  }

  const separator = message.indexOf(" ", prefix.length);
  if (separator === -1) {
    throw new Error("Expected '[ui action] <name> <json object>'.");
  }

  const name = message.slice(prefix.length, separator);
  validateName(name);

  let values: unknown;
  try {
    values = JSON.parse(message.slice(separator + 1));
  } catch {
    throw new Error("Expected '[ui action] <name> <json object>'.");
  }

  if (
    values === null ||
    Array.isArray(values) ||
    typeof values !== "object" ||
    Object.entries(values).some(
      ([key, value]) => typeof key !== "string" || typeof value !== "string",
    )
  ) {
    throw new Error("UI action values must be a JSON object containing strings.");
  }

  return { name, values: values as Record<string, string> };
}

export function isUiAction(message: string): boolean {
  return message.startsWith(prefix);
}
