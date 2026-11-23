from dataclasses import dataclass

from car_agent import SearchResult

TOKENS_PER_PRICE_UNIT = 1_000_000
CACHE_READ_FACTOR = 0.1
CACHE_WRITE_FACTOR = 1.25


@dataclass(frozen=True, slots=True)
class Price:
    input_usd: float
    output_usd: float

    def cost_usd(self, result: SearchResult) -> float:
        cached = result.cache_read_tokens + result.cache_write_tokens
        input_units = (
            result.input_tokens
            - cached
            + CACHE_READ_FACTOR * result.cache_read_tokens
            + CACHE_WRITE_FACTOR * result.cache_write_tokens
        )
        usd = input_units * self.input_usd + result.output_tokens * self.output_usd
        return usd / TOKENS_PER_PRICE_UNIT


PRICES = {
    "claude-haiku-5-5": Price(input_usd=0.10, output_usd=0.50),
    "claude-sonnet-5-5": Price(input_usd=2.00, output_usd=10.00),
}


def price_of(model_id: str) -> Price:
    for name, price in PRICES.items():
        if name in model_id:
            return price
    msg = (
        f"No price is known for the model {model_id!r}. The id must contain one of: "
        f"{', '.join(PRICES)}. Add the price to PRICES in car_evals/cost.py."
    )
    raise ValueError(msg)
