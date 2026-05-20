import os

from mistralai.client import Mistral


def _build_prompt(
    bought_cars: list[dict],
    sold_cars: list[dict],
    stock_cars: list[dict],
    stats: dict,
) -> str:
    lines = []

    if bought_cars:
        lines.append("=== KØBTE BILER ===")
        for c in bought_cars:
            lines.append(
                f"- {c.get('model_display', 'Ukendt')} ({c.get('modelår', '?')}), "
                f"brændstof: {c.get('brændstof', '?')}, "
                f"pris: {c.get('pris', 0):,.0f} DKK, "
                f"dato: {c.get('dato', '?')}"
            )
    else:
        lines.append("=== KØBTE BILER ===\nIngen data.")

    if sold_cars:
        lines.append("\n=== SOLGTE BILER ===")
        for c in sold_cars:
            lines.append(
                f"- {c.get('model_display', 'Ukendt')} ({c.get('modelår', '?')}), "
                f"brændstof: {c.get('brændstof', '?')}, "
                f"pris: {c.get('pris', 0):,.0f} DKK, "
                f"dato: {c.get('dato', '?')}"
            )
    else:
        lines.append("\n=== SOLGTE BILER ===\nIngen data.")

    if stock_cars:
        lines.append("\n=== BILER PÅ LAGER ===")
        for c in stock_cars:
            lines.append(
                f"- {c.get('model_display', 'Ukendt')} ({c.get('modelår', '?')}), "
                f"brændstof: {c.get('brændstof', '?')}, "
                f"indkøbspris: {c.get('pris', 0):,.0f} DKK"
            )
    else:
        lines.append("\n=== BILER PÅ LAGER ===\nIngen biler på lager.")

    stats_block = (
        f"Gns. pris (alle handler): {stats.get('avg', 0):,.0f} DKK\n"
        f"Median pris: {stats.get('median', 0):,.0f} DKK\n"
        f"Laveste pris: {stats.get('min', 0):,.0f} DKK\n"
        f"Højeste pris: {stats.get('max', 0):,.0f} DKK\n"
        f"Total lagerværdi: {stats.get('stock_value', 0):,.0f} DKK\n"
        f"Samlet salgsindtægt: {stats.get('sold_revenue', 0):,.0f} DKK"
    )

    data_block = "\n".join(lines)

    return (
        "Du er en erfaren bilhandelsanalytiker. "
        "Nedenfor er en liste over en forhandlers seneste køb, salg og lagerbeholdning samt nøgletal.\n\n"
        f"{data_block}\n\n"
        f"=== NØGLETAL ===\n{stats_block}\n\n"
        "Svar på dansk og strukturer svaret således:\n"
        "1. En kort opsummering af handelsmønstret (2-3 sætninger).\n"
        "2. En vurdering af prisniveauet (om priserne virker lave, rimelige eller høje).\n"
        "3. 2-3 konkrete anbefalinger til forhandleren.\n"
        "4. Grafforklaring: Forklar kort hvad de tre grafer viser i praksis for denne forhandler: "
        "(a) Køb og salg over tid, (b) Lagerudvikling over tid, (c) Prisfordeling. "
        "Brug de konkrete tal fra data.\n"
        "Hold hvert punkt kort og præcist."
    )


async def generate_trade_analysis(
    bought_cars: list[dict],
    sold_cars: list[dict],
    stock_cars: list[dict],
    stats: dict,
) -> str:
    api_key = os.getenv("MISTRAL_API_KEY")
    model = os.getenv("MISTRAL_MODEL", "mistral-small-latest")

    if not api_key:
        raise ValueError("MISTRAL_API_KEY mangler i miljøvariabler")

    prompt = _build_prompt(bought_cars, sold_cars, stock_cars, stats)

    client = Mistral(api_key=api_key)
    response = await client.chat.complete_async(
        model=model,
        messages=[{"role": "user", "content": prompt}],
    )
    if response is None or not response.choices:
        raise ValueError("Tomt svar fra Mistral API")
    choice = response.choices[0]
    if choice is None or choice.message is None:
        raise ValueError("Tomt svar fra Mistral API")
    content = choice.message.content
    if not isinstance(content, str):
        raise ValueError("Uventet svarformat fra Mistral API")
    return content
