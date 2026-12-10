import { z } from "zod";

const text = z.object({
  type: z.literal("text"),
  content: z.string().describe("A short paragraph of plain text."),
});

const status = z.object({
  type: z.literal("status"),
  orderId: z.string().describe("Normalized customer-facing order id."),
  status: z.string(),
  expectedDelivery: z.string(),
  nextAction: z.string(),
});

const formField = z.object({
  name: z.string().describe("Key included in the submitted values."),
  label: z.string(),
  kind: z.enum(["text", "select"]),
  options: z.array(z.string()).optional().describe("Choices when kind is select."),
  value: z.string().optional().describe("Optional pre-filled value."),
});

const form = z.object({
  type: z.literal("form"),
  title: z.string(),
  action: z.string().describe("Action name returned when the form is submitted."),
  submit: z.string().default("Submit"),
  fields: z.array(formField),
});

const button = z.object({
  type: z.literal("button"),
  label: z.string(),
  action: z.string().describe("Action name returned when the button is clicked."),
  values: z.record(z.string(), z.string()).default({}),
});

export const component = z.discriminatedUnion("type", [text, status, form, button]);
export const componentList = z.array(component);
export type Component = z.infer<typeof component>;
