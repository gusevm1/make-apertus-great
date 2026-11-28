from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from pydantic import BaseModel


@dataclass(frozen=True)
class TurnResult:
    tool_call_id: UUID
    tool_name: str
    result: dict[str, Any]


@dataclass(frozen=True)
class Turn:
    conversation_id: UUID
    # The call that runs now; its row is stored already, so what the tool stores may point to it.
    call_id: UUID
    # The turn's earlier calls that returned a result, oldest first.
    results: list[TurnResult]


# One line of the confirmation sheet, such as "Debit account: Privatkonto".
@dataclass(frozen=True)
class SheetLine:
    label: str
    value: str
    # A second, quieter line, such as the account's IBAN.
    detail: str | None = None


@dataclass(frozen=True)
class Tool[ArgsT: BaseModel]:
    name: str
    # What a person reads while the tool runs, such as "Search the web".
    title: str
    # A lucide icon name in kebab case, such as "globe".
    icon: str
    description: str
    args_schema: type[ArgsT]
    handler: Callable[[ArgsT], Awaitable[BaseModel]] | None = None
    # For a tool that builds on the turn's earlier results instead of on its arguments alone.
    turn_handler: Callable[[ArgsT, Turn], Awaitable[BaseModel]] | None = None
    # What the customer reads before allowing a call in the page; None: it runs without asking.
    confirmation: str | None = None
    # Lines the sheet shows instead of the arguments; an AppError refuses the call before asking.
    sheet: Callable[[ArgsT], Awaitable[list[SheetLine]]] | None = None
    # A line the server adds under an answer built on this tool's result, or None.
    pointer: Callable[[dict[str, Any], str], str | None] | None = None
    # The customer may change the arguments in the page before allowing the call.
    is_editable: bool = False

    def __post_init__(self) -> None:
        if (self.handler is None) == (self.turn_handler is None):
            raise ValueError(f"Tool {self.name} needs exactly one of handler and turn_handler")


@dataclass(frozen=True)
class TurnScope:
    """A small tool set the turn's first decision tries before the full one, such as the board's."""

    # What the customer sees beside the chat, put in front of their message; already escaped.
    context: str
    # The scoped decision's job, put into its system prompt.
    guide: str
    tools: list[Tool[Any]]
    # The calls, as (tool, arguments), the server makes for a question when the decision made
    # none and needs no look-up, so the tiles that answer it reach the answer.
    fallback: Callable[[str], list[tuple[str, dict[str, Any]]]] | None = None
    # The tile the customer asked about, kept on their message as {"id", "title"}.
    tile: dict[str, str] | None = None
