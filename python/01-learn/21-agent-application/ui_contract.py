"""Typed UI components shared by the agent and browser application."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, TypeAdapter


class Text(BaseModel):
    type: Literal["text"]
    content: str = Field(description="A short paragraph of plain text.")


class Status(BaseModel):
    type: Literal["status"]
    order_id: str = Field(description="Normalized customer-facing order id.")
    status: str
    expected_delivery: str
    next_action: str


class FormField(BaseModel):
    name: str = Field(description="Key included in the submitted values.")
    label: str
    kind: Literal["text", "select"]
    options: list[str] | None = Field(default=None, description="Choices when kind is select.")
    value: str | None = Field(default=None, description="Optional pre-filled value.")


class Form(BaseModel):
    type: Literal["form"]
    title: str
    action: str = Field(description="Action name returned when the form is submitted.")
    submit: str = "Submit"
    fields: list[FormField]


class Button(BaseModel):
    type: Literal["button"]
    label: str
    action: str = Field(description="Action name returned when the button is clicked.")
    values: dict[str, str] = Field(
        default_factory=dict,
        description="Values returned with the action, such as an order id.",
    )


Component = Annotated[Text | Status | Form | Button, Field(discriminator="type")]
COMPONENT_LIST = TypeAdapter(list[Component])


def component_schema() -> dict:
    """Return the JSON Schema shown to the model by the render tool."""

    return COMPONENT_LIST.json_schema()
