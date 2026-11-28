from uuid import UUID, uuid4

import httpx2

from app.core.tools import TurnScope
from app.features.boards.dependencies import BoardTurns, get_board_turns
from app.main import app

SHOPS = {"merchants": ["Migros", "Wohnbau"], "period": "last_month"}


async def _create(client: httpx2.AsyncClient, template: str, args: dict) -> httpx2.Response:
    board = (await client.post("/api/boards", json={"name": "Mine"})).json()
    return await client.post(
        f"/api/boards/{board['id']}/tiles", json={"template": template, "args": args}
    )


async def test_shops_come_largest_first_unless_the_tile_asks_smallest_first(
    client: httpx2.AsyncClient,
) -> None:
    default = (await _create(client=client, template="merchant_spending", args=SHOPS)).json()
    smallest = (
        await _create(
            client=client,
            template="merchant_spending",
            args={**SHOPS, "order": "smallest_first", "view": "donut"},
        )
    ).json()

    assert [row["merchant"] for row in default["payload"]["rows"]] == ["Wohnbau", "Migros"]
    assert default["args"] == SHOPS
    assert default["payload"]["view"] == "bars"
    assert [row["merchant"] for row in smallest["payload"]["rows"]] == ["Migros", "Wohnbau"]
    assert smallest["payload"]["rows"][1]["share"] == 1
    assert smallest["payload"]["view"] == "donut"


async def test_a_view_the_template_cannot_draw_is_refused(client: httpx2.AsyncClient) -> None:
    line = await _create(client=client, template="monthly_spending", args={"view": "line"})
    donut = await _create(client=client, template="monthly_spending", args={"view": "donut"})
    due = await _create(client=client, template="due_soon", args={"view": "donut"})

    assert line.status_code == 201, line.text
    assert line.json()["payload"]["view"] == "line"
    assert donut.status_code == 400
    assert due.status_code == 400


async def test_a_message_keeps_the_tile_it_asked_about(client: httpx2.AsyncClient) -> None:
    tile = {"id": str(uuid4()), "title": "Spending per month"}

    def board_turns() -> BoardTurns:
        async def board_turn(board_id: UUID | None, tile_id: UUID | None) -> TurnScope | None:
            return TurnScope(context="", guide="", tools=[], tile=None if tile_id is None else tile)

        return board_turn

    app.dependency_overrides[get_board_turns] = board_turns
    url = f"/api/conversations/{(await client.post('/api/conversations', json={})).json()['id']}"
    board_id = str(uuid4())

    try:
        asked = await client.post(
            f"{url}/messages",
            json={"content": "Make it a line.", "board_id": board_id, "tile_id": tile["id"]},
        )
        await client.post(f"{url}/messages", json={"content": "Thanks.", "board_id": board_id})
    finally:
        del app.dependency_overrides[get_board_turns]

    assert asked.status_code == 201, asked.text
    questions = [m for m in (await client.get(f"{url}/messages")).json() if m["role"] == "user"]
    assert [question["tile"] for question in questions] == [tile, None]


async def test_payments_due_soon_come_by_date_unless_the_tile_sorts_them_by_amount(
    client: httpx2.AsyncClient,
) -> None:
    by_date = (await _create(client=client, template="due_soon", args={"days": 90})).json()
    largest = (
        await _create(
            client=client, template="due_soon", args={"days": 90, "order": "largest_first"}
        )
    ).json()

    dates = [row["due"] for row in by_date["payload"]["rows"]]
    amounts = [float(row["amount_chf"]) for row in largest["payload"]["rows"]]
    assert len(dates) > 1
    assert dates == sorted(dates)
    assert amounts == sorted(amounts, reverse=True)
    assert {row["id"] for row in largest["payload"]["rows"]} == {
        row["id"] for row in by_date["payload"]["rows"]
    }


async def test_accounts_keep_their_order_unless_the_tile_sorts_them(
    client: httpx2.AsyncClient,
) -> None:
    args = {"account_ids": ["ACC-PRIV", "ACC-TAX"]}
    plain = await _create(client=client, template="account_balances", args=args)
    smallest = await _create(
        client=client, template="account_balances", args={**args, "order": "smallest_first"}
    )
    largest = await _create(
        client=client, template="account_balances", args={**args, "order": "largest_first"}
    )

    assert plain.status_code == 201, plain.text
    up = [float(row["balance_chf"]) for row in smallest.json()["payload"]["rows"]]
    down = [float(row["balance_chf"]) for row in largest.json()["payload"]["rows"]]
    assert len(up) == 2
    assert up == sorted(up)
    assert down == sorted(down, reverse=True)


def test_a_change_to_the_same_arguments_changes_nothing() -> None:
    from app.features.boards.tools import changes_nothing

    args = {"account_ids": ["ACC-TAX", "ACC-RES"]}
    assert changes_nothing(args=args, changes={"account_ids": ["ACC-TAX", "ACC-RES"]})
    assert changes_nothing(args=args, changes={"order": None})
    assert not changes_nothing(args=args, changes={"order": "largest_first"})
    assert not changes_nothing(args=args, changes={"account_ids": ["ACC-TAX"]})
