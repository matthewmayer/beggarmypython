#!/usr/bin/env python3
"""Generate an HTML visualization of every step in Christopher Long's
shortest possible Beggar-My-Neighbour cycle (38 turns, 6 tricks).
"""

import html
import sys
from pathlib import Path

import beggarmypython

SHORTEST_CYCLE_HANDS = (
    "A---QK-A-----Q---Q-A---QK-",
    "-----J----J-K-J--AK-----J-",
)


def record_game(hands):
    """Play a game and record every card play and trick pickup until it
    terminates or completes its first cycle.
    """
    a, b = hands
    stack = ""
    turns = 0
    tricks = 0
    player = 1  # 1 = Player 1, -1 = Player 2

    visited = {}  # status -> (turn, trick, step_index)
    steps = [
        {
            "kind": "start",
            "turn": 0,
            "trick": 0,
            "actor": None,
            "card": None,
            "label": "Initial deal",
            "a": a,
            "b": b,
            "stack": stack,
            "in_cycle": False,
        }
    ]

    while a and b:
        battle_in_progress = False
        cards_to_play = 1

        while cards_to_play > 0:
            if player == 1:
                if not a:
                    break
                next_card, a = a[0], a[1:]
                actor = 1
            else:
                if not b:
                    break
                next_card, b = b[0], b[1:]
                actor = 2

            turns += 1
            stack += next_card

            if next_card not in ("A", "K", "Q", "J"):
                if battle_in_progress:
                    cards_to_play -= 1
                else:
                    player *= -1
                card_desc = "non-court"
            else:
                battle_in_progress = True
                cards_to_play = beggarmypython.penalty_value_of(next_card)
                player *= -1
                card_desc = next_card

            steps.append(
                {
                    "kind": "play",
                    "turn": turns,
                    "trick": tricks + 1,
                    "actor": actor,
                    "card": next_card,
                    "label": f"P{actor} plays {card_desc}",
                    "a": a,
                    "b": b,
                    "stack": stack,
                    "in_cycle": False,
                }
            )

        # End of trick: the non-losing player picks up the center pile
        tricks += 1
        pile_size = len(stack)
        if player == 1:
            winner = 2
            b += stack
        else:
            winner = 1
            a += stack
        stack = ""
        player *= -1

        status = f"{a}/{b}/{stack}"
        step = {
            "kind": "trick",
            "turn": turns,
            "trick": tricks,
            "actor": winner,
            "card": None,
            "label": f"P{winner} wins trick {tricks} (+{pile_size})",
            "a": a,
            "b": b,
            "stack": stack,
            "in_cycle": False,
        }
        steps.append(step)

        if status in visited:
            _, _, start_idx = visited[status]
            for s in steps[start_idx:]:
                s["in_cycle"] = True
            break

        visited[status] = (turns, tricks, len(steps) - 1)

    return steps


def render_cards(cards, highlight_last=False):
    """Render a string of cards as compact HTML playing cards."""
    if not cards:
        return '<span class="empty-pile">empty</span>'

    parts = ['<div class="card-row">']
    last_idx = len(cards) - 1
    for i, card in enumerate(cards):
        is_last = highlight_last and i == last_idx
        extra_cls = " card-new" if is_last else ""
        if card in ("A", "K", "Q", "J"):
            cls = f"card card-{card.lower()}{extra_cls}"
            label = card
            title = {"A": "Ace (4)", "K": "King (3)", "Q": "Queen (2)", "J": "Jack (1)"}[card]
        else:
            cls = f"card card-plain{extra_cls}"
            label = "&middot;"
            title = "Non-court card"
        parts.append(f'<span class="{cls}" title="{title}">{label}</span>')
    parts.append("</div>")
    return "".join(parts)


def render_html(steps, hands):
    """Build a standalone HTML page showing all steps of the game."""
    rows_html = []
    for step in steps:
        row_classes = [f"row-{step['kind']}"]
        if step["in_cycle"]:
            row_classes.append("row-cycle")

        turn_badge = (
            f'<span class="turn-num">T{step["turn"]}</span>'
            if step["turn"] > 0
            else '<span class="turn-num">Start</span>'
        )

        p1_cards = render_cards(step["a"])
        p2_cards = render_cards(step["b"])
        pile_cards = render_cards(step["stack"], highlight_last=(step["kind"] == "play"))

        rows_html.append(
            f"""      <tr class="{' '.join(row_classes)}">
        <td class="col-step">
          <div class="step-meta">{turn_badge}<span class="step-label">{html.escape(step['label'])}</span></div>
        </td>
        <td class="col-hand">
          <div class="hand-wrap"><span class="count">{len(step['a'])}</span>{p1_cards}</div>
        </td>
        <td class="col-hand">
          <div class="hand-wrap"><span class="count">{len(step['b'])}</span>{p2_cards}</div>
        </td>
        <td class="col-pile">
          <div class="hand-wrap"><span class="count">{len(step['stack'])}</span>{pile_cards}</div>
        </td>
      </tr>"""
        )

    a_init, b_init = hands
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Beggar-My-Neighbour — Shortest Cycle (Christopher Long, 2026)</title>
  <style>
    :root {{
      --bg: #f8fafc;
      --surface: #ffffff;
      --border: #e2e8f0;
      --text: #0f172a;
      --muted: #64748b;
      --trick-bg: #f1f5f9;
      --cycle-bg: #ecfdf5;
      --cycle-border: #10b981;
    }}

    * {{
      box-sizing: border-box;
    }}

    body {{
      margin: 0;
      padding: 16px;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.4;
    }}

    header {{
      max-width: 1440px;
      margin: 0 auto 20px;
    }}

    h1 {{
      margin: 0 0 6px;
      font-size: 1.45rem;
      font-weight: 700;
    }}

    .subtitle {{
      margin: 0 0 14px;
      color: var(--muted);
      font-size: 0.92rem;
    }}

    .legend {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 14px;
      padding: 10px 14px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 8px;
      font-size: 0.84rem;
      color: var(--muted);
    }}

    .legend-item {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }}

    .legend-swatch {{
      display: inline-block;
      width: 18px;
      height: 14px;
      background: var(--cycle-bg);
      border: 1px solid var(--border);
      border-left: 4px solid var(--cycle-border);
      border-radius: 2px;
    }}

    .legend-note {{
      margin-left: auto;
      font-size: 0.8rem;
    }}

    .table-wrap {{
      max-width: 1440px;
      margin: 0 auto;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      overflow-x: auto;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    }}

    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.85rem;
    }}

    thead th {{
      position: sticky;
      top: 0;
      z-index: 2;
      background: #0f172a;
      color: #f8fafc;
      text-align: left;
      padding: 10px 12px;
      font-weight: 600;
      font-size: 0.82rem;
      letter-spacing: 0.02em;
      white-space: nowrap;
    }}

    tbody td {{
      padding: 4px 6px;
      border-bottom: 1px solid var(--border);
      vertical-align: middle;
    }}

    tbody tr.row-start {{
      background: #f8fafc;
      font-weight: 500;
    }}

    tbody tr.row-trick {{
      background: var(--trick-bg);
    }}

    tbody tr.row-cycle {{
      background: var(--cycle-bg);
    }}

    tbody tr.row-trick.row-cycle {{
      background: #d1fae5;
    }}

    tbody tr.row-cycle td:first-child {{
      border-left: 4px solid var(--cycle-border);
    }}

    .col-step {{
      white-space: nowrap;
    }}

    .col-hand,
    .col-pile {{
      white-space: nowrap;
    }}

    .step-meta {{
      display: flex;
      align-items: center;
      gap: 7px;
    }}

    .turn-num {{
      display: inline-block;
      min-width: 36px;
      padding: 1px 6px;
      border-radius: 4px;
      background: #e2e8f0;
      color: #334155;
      font-size: 0.74rem;
      font-weight: 700;
      text-align: center;
      font-variant-numeric: tabular-nums;
    }}

    .row-trick .turn-num {{
      background: #cbd5e1;
      color: #0f172a;
    }}

    .step-label {{
      font-size: 0.82rem;
      color: var(--text);
    }}

    .row-trick .step-label {{
      font-weight: 600;
    }}

    .hand-wrap {{
      display: flex;
      align-items: center;
      gap: 5px;
    }}

    .count {{
      display: inline-block;
      min-width: 16px;
      font-size: 0.7rem;
      font-weight: 600;
      color: var(--muted);
      text-align: right;
      font-variant-numeric: tabular-nums;
      flex-shrink: 0;
    }}

    .card-row {{
      display: flex;
      flex-wrap: nowrap;
      gap: 1px;
      align-items: center;
    }}

    .card {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 12px;
      height: 18px;
      border-radius: 2px;
      font-size: 9px;
      font-weight: 700;
      line-height: 1;
      user-select: none;
      box-shadow: 0 1px 1px rgba(15, 23, 42, 0.14);
      flex-shrink: 0;
    }}

    .card-plain {{
      background: #ffffff;
      color: #cbd5e1;
      border: 1px solid #cbd5e1;
    }}

    .card-a {{
      background: #dc2626;
      color: #ffffff;
      border: 1px solid #b91c1c;
    }}

    .card-k {{
      background: #7c3aed;
      color: #ffffff;
      border: 1px solid #6d28d9;
    }}

    .card-q {{
      background: #2563eb;
      color: #ffffff;
      border: 1px solid #1d4ed8;
    }}

    .card-j {{
      background: #d97706;
      color: #ffffff;
      border: 1px solid #b45309;
    }}

    .card-new {{
      outline: 2px solid #0f172a;
      outline-offset: 1px;
    }}

    .empty-pile {{
      font-size: 0.78rem;
      color: #94a3b8;
      font-style: italic;
    }}
  </style>
</head>
<body>
  <header>
    <h1>Beggar-My-Neighbour: Shortest Possible Cycle</h1>
    <p class="subtitle">
      Christopher Long (2026) &mdash; 38 turns and 6 tricks per cycle.
      Initial hands: <code>{html.escape(a_init)}</code> / <code>{html.escape(b_init)}</code>
    </p>
    <div class="legend">
      <span class="legend-item"><span class="card card-plain">&middot;</span> Non-court</span>
      <span class="legend-item"><span class="card card-j">J</span> Jack (1)</span>
      <span class="legend-item"><span class="card card-q">Q</span> Queen (2)</span>
      <span class="legend-item"><span class="card card-k">K</span> King (3)</span>
      <span class="legend-item"><span class="card card-a">A</span> Ace (4)</span>
      <span class="legend-item"><span class="legend-swatch"></span> Repeating cycle (38 turns, 6 tricks)</span>
      <span class="legend-note">Cards are played from the left and won cards are added to the right.</span>
    </div>
  </header>

  <main class="table-wrap">
    <table>
      <thead>
        <tr>
          <th>Step</th>
          <th>Player 1</th>
          <th>Player 2</th>
          <th>Center Pile</th>
        </tr>
      </thead>
      <tbody>
{chr(10).join(rows_html)}
      </tbody>
    </table>
  </main>
</body>
</html>
"""


def main():
    output_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("shortest_cycle.html")
    steps = record_game(SHORTEST_CYCLE_HANDS)
    page = render_html(steps, SHORTEST_CYCLE_HANDS)
    output_path.write_text(page, encoding="utf-8")
    print(f"Wrote {len(steps)} steps to {output_path}")


if __name__ == "__main__":
    main()
